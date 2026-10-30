# 短链接项目升级方案

## 1. 改造定位

本项目不采用“到处加中间件”的改造方式。最终形成两个相互配合的主题：

> 将 Spring Cloud Gateway、Nacos、OpenFeign 的部署结构收敛为模块化单体；将访问统计升级为可重试、可观测、可幂等落库的 RocketMQ 生产链路，同时修复短链双写和缓存更新的事务边界。

改造完成后，简历可以真实表达：

- 做过消息中间件替换，而不只是调用过 RocketMQ API。
- 理解投递语义、重试、死信、消费幂等和故障处理。
- 能处理数据库与缓存的一致性。
- 能根据业务规模做出“单体优先、按需拆分”的架构判断。
- 能用指标和压测证明改造效果。

### 1.1 为什么不需要微服务

当前业务规模、团队规模和部署需求不支持微服务带来的复杂度：

- 用户、分组、短链和统计属于同一业务域，共享数据库和业务规则。
- 项目由个人完成，没有多团队独立发布需求。
- 核心扩展需求是短链跳转实例水平扩容，不需要所有模块独立部署。
- Gateway、Nacos、OpenFeign 会额外引入网络故障、服务发现、链路追踪和多部署单元成本。
- 这个项目真正有面试价值的是缓存、分片、消息可靠性、幂等和数据一致性，不是增加服务数量。

因此最终采用**模块化单体**：

- 保留 `admin`、`project` 的代码边界。
- 只部署一个 `aggregation` Spring Boot 进程。
- admin 通过本地 Service Bean 调用 project，不经过 HTTP。
- 登录鉴权由应用内 Servlet Filter/Interceptor 完成。
- 前端直接访问聚合应用端口 8003。
- 未来只有在独立扩容、团队拆分或数据库边界明确后才考虑拆成微服务。

## 2. 当前实现与目标

| 能力 | 当前实现 | 目标实现 | 改造原因 |
|---|---|---|---|
| 部署架构 | Gateway + Nacos + OpenFeign + aggregation | 单个 Spring Boot 聚合应用 | 降低部署和调用复杂度，保留模块边界 |
| 统计消息通道 | Redis Stream 消费组 | RocketMQ 普通消息 | 获得独立消息服务、消费重试、死信和更成熟的运维能力 |
| 统计投递 | 跳转请求同步写 Stream | RocketMQ 异步发送 | 避免跳转线程等待消息发送结果 |
| 重复消费 | Redis 状态 Key，有效期约 2 分钟 | Redis 快速去重 + 数据库事件唯一键兜底 | 防止窗口过期、进程崩溃后重复累加 |
| 消费失败 | 自动确认，异常处理能力有限 | 成功再确认，失败重试，超过次数进入死信 | 提升消息可靠性 |
| 创建短链 | `t_link` 和 `t_link_goto` 无统一事务 | 本地事务内成对写入，提交后更新缓存 | 避免半成功脏数据 |
| 修改短链 | 更新后直接删缓存 | 事务提交后删缓存 | 避免数据库回滚但缓存已失效或更新 |
| 可观测性 | 基础日志 | 跳转、缓存、发送、消费、死信指标 | 证明优化有效并支持故障定位 |
| 验证方式 | 功能验证为主 | 故障注入 + 重复消费 + JMeter | 形成可展示的工程证据 |

## 3. 目标架构

### 3.1 短链创建

```text
Client
  -> aggregation process
  -> admin ShortLinkController
  -> local ShortLinkService call
  -> Transaction:
       insert t_link
       insert t_link_goto
  -> afterCommit:
       write Redis link cache
       add Bloom filter
       record creation metric
```

关键原则：

- 数据库写入必须先全部成功。
- 数据库事务回滚时，不能提前写缓存或布隆过滤器。
- 缓存写失败不回滚数据库，因为数据库是事实来源；通过指标告警和下次访问回源修复。

### 3.2 短链跳转与统计

```text
Client
  -> GET /{shortUri}
  -> Redis hit?
       yes -> build stats event -> async send RocketMQ -> 302
       no  -> Bloom filter
              -> negative cache
              -> Redisson lock
              -> double check
              -> query t_link_goto
              -> query t_link shard
              -> fill Redis
              -> build stats event
              -> async send RocketMQ
              -> 302
```

### 3.3 RocketMQ 消费

```text
RocketMQ Topic
  -> stats consumer group
  -> validate eventId
  -> Redis fast duplicate check
  -> acquire read lock by fullShortUrl
  -> query latest gid
  -> local transaction:
       insert stats event ledger with unique eventId
       update aggregate statistics
  -> mark Redis completed
  -> acknowledge message

Failure:
  -> retry with RocketMQ
  -> max retries
  -> dead-letter queue
  -> alert and manual replay tool
```

## 4. RocketMQ 设计

### 4.1 Topic 与消息模型

建议配置：

```text
topic: short-link-stats
tag: access
producerGroup: short-link-stats-producer
consumerGroup: short-link-stats-consumer
```

消息体：

```json
{
  "eventId": "全局唯一事件ID",
  "fullShortUrl": "nurl.ink/abc123",
  "gid": "可选，仅作追踪，不作为最终落库依据",
  "uv": "访客标识",
  "uvFirstFlag": true,
  "uipFirstFlag": true,
  "remoteAddr": "1.2.3.4",
  "os": "Windows",
  "browser": "Chrome",
  "device": "PC",
  "network": "WiFi",
  "eventTime": 1760000000000
}
```

RocketMQ 消息 Key 必须设置成 `eventId`，用于日志检索、问题定位和幂等处理。

### 4.2 发送策略

跳转是热路径，默认使用异步发送：

- 不阻塞用户跳转。
- 回调中记录成功、失败和耗时指标。
- 失败时输出完整消息 Key 和错误原因。
- 如果业务要求统计零丢失，应改为同步发送或引入 Outbox，但会增加跳转延迟和复杂度。

不建议在没有业务要求时直接使用事务消息。当前统计事件允许极小概率丢失，优先保证跳转性能和系统简单性。

### 4.3 消费语义

目标不是宣传“Exactly Once”，而是：

> RocketMQ 至少投递一次，消费端通过事件唯一键保证数据库副作用幂等。

消费成功才确认消息；可恢复异常抛出以触发 RocketMQ 重试；不可恢复异常记录后进入死信。

## 5. 数据库幂等与统计一致性

### 5.1 新增统计事件表

```sql
CREATE TABLE t_link_stats_event (
    event_id       varchar(64) NOT NULL COMMENT '统计事件唯一ID',
    full_short_url varchar(128) NOT NULL COMMENT '完整短链接',
    event_time     datetime NOT NULL COMMENT '事件发生时间',
    create_time    datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (event_id),
    KEY idx_link_time (full_short_url, event_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

消费事务：

1. 插入 `t_link_stats_event`。
2. 如果发生唯一键冲突，说明该事件已经成功落库，直接确认消息。
3. 如果插入成功，在同一事务内更新 `t_link` 总量、当日统计和维度统计。
4. 事务提交后才标记 Redis 幂等状态。

这样即使出现以下情况，也不会重复累加：

- Redis 幂等 Key 过期。
- 消费成功后、返回 ACK 前进程宕机。
- RocketMQ 重试投递同一消息。

Redis 只作为快速过滤层，数据库唯一事件表作为最终正确性保障。

### 5.2 分组迁移并发

保留 `fullShortUrl` 维度的 Redisson 读写锁：

- 分组迁移拿写锁。
- 统计消费拿读锁。
- 消费时重新查询最新 `gid`，不信任消息中的旧 `gid`。

## 6. 短链写入事务与缓存更新

### 6.1 创建

默认创建和加锁创建都应满足：

```text
@Transactional
create:
  generate short URI
  insert t_link
  insert t_link_goto
commit
afterCommit:
  cache link
  add Bloom filter
```

异常注入测试：

- 模拟 `t_link` 插入成功。
- 模拟 `t_link_goto` 插入失败。
- 断言事务回滚后不存在任何一张表残留。
- 断言缓存和布隆过滤器未写入。

### 6.2 修改

修改原链接、有效期或分组时：

1. 开启事务。
2. 更新业务表和需要迁移的路由记录。
3. 提交事务。
4. `afterCommit` 删除跳转缓存和必要的空值缓存。

禁止在事务提交前写缓存或删除缓存，因为数据库仍可能回滚。

## 7. 可观测性设计

新增 Micrometer 指标：

| 指标 | 类型 | 用途 |
|---|---|---|
| `shortlink_redirect_total{result}` | Counter | 统计 cache_hit、db_reload、bloom_reject、not_found 等结果 |
| `shortlink_redirect_duration` | Timer | 跳转请求耗时与 P95/P99 |
| `shortlink_cache_load_total{result}` | Counter | 缓存回源成功和失败 |
| `shortlink_stats_publish_total{result}` | Counter | RocketMQ 发送成功、失败和耗时 |
| `shortlink_stats_consume_total{result}` | Counter | 成功、重复、失败、死信 |
| `shortlink_stats_consume_duration` | Timer | 消费处理耗时 |

最低验收：

- Prometheus 端点能看到以上指标。
- 正常访问、无效短码、数据库回源、消息发送失败能分别观察到指标变化。
- 面试时能用指标说明改造前后差异，而不是只说“性能更好”。

## 8. 代码改造范围

预计涉及：

- 移除 Gateway、Nacos Discovery、OpenFeign 和 Spring Cloud LoadBalancer 依赖。
- 移除 `gateway` 模块的构建与启动依赖。
- 将 admin 对 `ShortLinkActualRemoteService` 的 HTTP 调用替换为本地 Service 调用。
- 将 token 校验和用户上下文处理迁移到应用内过滤器或拦截器。
- 将前端代理地址从 8000 改为 8003。
- 清理 `@EnableDiscoveryClient`、`@EnableFeignClients` 和 Nacos 配置。
- 如果保留 Sentinel 限流，移除 `spring-cloud-starter-alibaba-sentinel`，使用独立的 `sentinel-core` 与 `sentinel-annotation-aspectj`；不保留限流时一并删除。
- 删除不再使用的 Spring Cloud BOM 和 `aggregation.remote-url` 配置。
- `project` 的消息依赖、配置和生产消费者。
- `project` 的统计事件 ID、RocketMQ Producer、Consumer。
- 新增统计事件实体、Mapper 和幂等服务。
- `ShortLinkServiceImpl.createShortLink`。
- `ShortLinkServiceImpl.createShortLinkByLock`。
- `ShortLinkServiceImpl.updateShortLink`。
- 事务提交后的缓存服务。
- Micrometer 指标配置。
- `resources/database` 下的新表 SQL。
- 单元测试、集成测试和故障注入测试。

不在本次范围内：

- 重写前端。
- 重写所有用户、分组和回收站模块。
- 引入 Kubernetes。
- 为了简历堆叠更多中间件。
- 在没有业务需求时使用 Seata 等分布式事务框架。
- 继续维护微服务网关和注册中心。

## 9. 分阶段实施

### 阶段 0：收敛为模块化单体

1. 保留当前多服务状态为对照标签或分支。
2. 将 admin 的 Feign 接口替换为本地 Service 调用。
3. 将 token 校验迁移为应用内 Filter/Interceptor。
4. 从构建中移除 gateway 和 Spring Cloud 依赖。
5. 只启动 aggregation，验证登录、创建、跳转和统计。
6. 修改前端代理为 8003。

退出条件：

- 不需要 Nacos 和 Gateway 即可启动完整系统。
- admin 与 project 仍保持模块边界。
- 鉴权、用户上下文、创建和跳转行为保持一致。

### 阶段 A：建立改造前业务基线

1. 在模块化单体上跑通创建、跳转、统计。
2. 保存 Redis Key、数据库记录和 Stream 消费证据。
3. 用 JMeter 测当前跳转和创建接口。

退出条件：

- 改造前数据可复现。
- 知道当前瓶颈和错误率。

### 阶段 B：接入 RocketMQ

1. 增加依赖与配置。
2. 实现 Topic、Producer 和 async send callback。
3. 实现 Consumer、重试和死信配置。
4. 通过配置切换 RocketMQ 和 Redis Stream，完成对照验证。
5. 验证通过后默认使用 RocketMQ。

退出条件：

- 访问短链能产生 RocketMQ 消息。
- Consumer 能完成统计落库。
- MQ 不可用时有明确日志和指标。

### 阶段 C：完成幂等落库

1. 增加 `t_link_stats_event`。
2. 消费事务内先写事件唯一键。
3. 重复消息不会二次增加统计。
4. Redis 幂等状态改为快速过滤层。

退出条件：

- 人工重复投递同一消息，统计只增加一次。
- Redis 缓存清空后重复投递，统计仍只增加一次。

### 阶段 D：修复事务与缓存时序

1. 创建双表写入增加事务。
2. 修改和迁移增加事务。
3. 缓存和布隆过滤器移动到提交后执行。
4. 增加异常注入测试。

退出条件：

- 第二张表失败时第一张表回滚。
- 事务失败时不产生缓存。
- 事务成功但缓存失败时，可回源修复并产生告警指标。

### 阶段 E：观测和压测

1. 增加指标与日志。
2. 执行重复消费、MQ 失败、缓存回源和事务回滚实验。
3. 重新压测。
4. 对比改造前后的成功率、P95/P99 和瓶颈。

退出条件：

- 所有指标可展示。
- 简历上的每个数字都有原始测试记录。

## 10. 面试防御边界

必须承认：

- RocketMQ 提供至少一次投递，不提供业务端天然 Exactly Once。
- 当前幂等依赖事件 ID 和数据库唯一键。
- 异步发送降低跳转延迟，但可能增加统计丢失风险。
- 如要求统计零丢失，需要同步发送、Outbox 或本地消息表。
- 单库本地事务不等于分布式事务。
- 读写锁保护的是短链分组迁移与统计并发，不是所有写入。
- 1 QPS Sentinel 规则只是演示配置，不代表生产限流策略。
- 当前目标不是微服务；模块化单体是主动的架构取舍，不是能力不足。
- 未来拆分微服务必须由独立部署、独立扩容或团队边界驱动。

## 11. 最终可展示成果

1. RocketMQ 替换前后架构图。
2. Gateway + Nacos + Feign 到模块化单体的改造前后架构图。
3. 正常消费、重试、死信和重复消费截图或日志。
4. 双表事务回滚测试。
5. Prometheus 指标展示。
6. JMeter 改造前后对比。
7. Git commits 和最终简历。

