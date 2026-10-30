# 短链接升级项目详细学习路线

## 1. 路线目标

本路线不要求先完整读懂整个仓库，而是沿着最终简历的主线，逐个打通：

```text
环境基线
-> 系统与请求链路
-> 数据模型与分片
-> 创建短链
-> 跳转缓存
-> 一致性与并发
-> RocketMQ 改造
-> 数据库幂等
-> 事务后缓存
-> 指标与压测
-> 简历与模拟面试
```

流程中的每个阶段都必须产出证据。没有实验和闭卷解释，不算完成。

配套文档：

- 技术方案：[01-upgrade-design.md](01-upgrade-design.md)
- 目标简历：[02-resume-target.md](02-resume-target.md)
- 71 篇教学文档逐篇用途：[00-master-plan.md](00-master-plan.md)

## 2. 开始前必须建立的规则

### 2.1 工作分支

正式改造前创建独立分支：

```text
main                 保留原项目基线
study/baseline       只做运行、实验和学习记录
feat/reliable-stats  RocketMQ、幂等、事务、指标改造
```

不要把实验代码、临时 SQL、个人密钥和个人笔记混在业务提交中。

### 2.2 每个阶段的学习循环

每个学习单元按以下顺序完成：

1. **预测**：先写下请求经过哪些类、表和中间件。
2. **查文档**：只读当前任务对应的教学文档。
3. **追源码**：从 Controller 追到 Service、Mapper、Redis 和 MQ。
4. **跑实验**：观察至少一次真实结果。
5. **做改造**：实现本阶段需要新增的能力。
6. **加测试**：证明正常和异常场景。
7. **闭卷输出**：30 秒回答、2 分钟回答和白板图。
8. **更新证据**：把结果写入实验记录和简历声明表。

### 2.3 交给 Agent 的任务格式

每次不要问“帮我讲讲这个项目”，而应给一个可验收任务，例如：

```text
我先预测了创建短链会经过 A -> B -> C。
请只指出我的预测与源码不一致的地方，
不要直接给出完整答案。
```

可以让我承担：

- 给最小代码阅读范围。
- 检查你的预测。
- 设计故障注入实验。
- 审查实现方案。
- 根据代码审查测试是否真的覆盖风险。
- 扮演面试官连续追问。

不应该让我替你完成主要理解过程。你至少要先写出自己的结论。

## 3. 仓库地图

### 3.1 模块职责

| 模块 | 职责 | 本路线中的优先级 |
|---|---|---|
| `console-vue` | 管理端页面 | 中，只用于发请求和观察 |
| `aggregation` | 最终唯一运行入口，加载 admin 与 project | 最高 |
| `admin` | 用户、分组、管理端接口，通过本地 Service 调用 project | 高 |
| `project` | 短链创建、跳转、统计、缓存、MQ | 最高 |
| `gateway` | 原项目的历史实现，最终不参与构建和部署 | 低，只做改造前对照 |
| `resources/database` | 数据库建表和测试数据 | 高 |

### 3.2 核心代码入口

| 主题 | 文件 |
|---|---|
| 聚合服务启动类 | [AggregationServiceApplication.java](../../aggregation/src/main/java/com/nageoffer/shortlink/aggregation/AggregationServiceApplication.java) |
| 外部创建入口 | [admin ShortLinkController.java](../../admin/src/main/java/com/nageoffer/shortlink/admin/controller/ShortLinkController.java) |
| 当前管理端远程调用（待移除） | [ShortLinkActualRemoteService.java](../../admin/src/main/java/com/nageoffer/shortlink/admin/remote/ShortLinkActualRemoteService.java) |
| 中台创建/跳转入口 | [project ShortLinkController.java](../../project/src/main/java/com/nageoffer/shortlink/project/controller/ShortLinkController.java) |
| 核心业务 | [ShortLinkServiceImpl.java](../../project/src/main/java/com/nageoffer/shortlink/project/service/impl/ShortLinkServiceImpl.java) |
| 回收站 | [RecycleBinServiceImpl.java](../../project/src/main/java/com/nageoffer/shortlink/project/service/impl/RecycleBinServiceImpl.java) |
| 聚合服务分片配置 | [aggregation shardingsphere-config-dev.yaml](../../aggregation/src/main/resources/shardingsphere-config-dev.yaml) |
| 后管分片配置 | [admin shardingsphere-config-dev.yaml](../../admin/src/main/resources/shardingsphere-config-dev.yaml) |
| 中台分片配置 | [project shardingsphere-config-dev.yaml](../../project/src/main/resources/shardingsphere-config-dev.yaml) |
| 分页 SQL | [LinkMapper.xml](../../project/src/main/resources/mapper/LinkMapper.xml) |
| Redis Key | [RedisKeyConstant.java](../../project/src/main/java/com/nageoffer/shortlink/project/common/constant/RedisKeyConstant.java) |
| 布隆过滤器 | [RBloomFilterConfiguration.java](../../project/src/main/java/com/nageoffer/shortlink/project/config/RBloomFilterConfiguration.java) |
| 当前统计生产 | [ShortLinkStatsSaveProducer.java](../../project/src/main/java/com/nageoffer/shortlink/project/mq/producer/ShortLinkStatsSaveProducer.java) |
| 当前统计消费 | [ShortLinkStatsSaveConsumer.java](../../project/src/main/java/com/nageoffer/shortlink/project/mq/consumer/ShortLinkStatsSaveConsumer.java) |
| 当前幂等 | [MessageQueueIdempotentHandler.java](../../project/src/main/java/com/nageoffer/shortlink/project/mq/idempotent/MessageQueueIdempotentHandler.java) |
| Sentinel 规则 | [SentinelRuleConfig.java](../../project/src/main/java/com/nageoffer/shortlink/project/config/SentinelRuleConfig.java) |
| 当前网关鉴权（待迁移） | [TokenValidateGatewayFilterFactory.java](../../gateway/src/main/java/com/nageoffer/shortlink/gateway/filter/TokenValidateGatewayFilterFactory.java) |

## 4. 阶段 0：建立可复现基线

### 目标

在改代码前先证明原始项目能运行，并保存所有后续对比所需的基线。

### 前置条件

- JDK 17。
- Maven。
- MySQL 8。
- Redis 5+。
- Node.js 16 或前端使用项目提供的静态包。
- 不需要 Nacos、Gateway 或 Spring Cloud。

### 先完成模块化单体改造

在做业务基线之前，先把原项目的微服务运行结构收敛掉：

1. 保留当前代码的独立分支或 Git tag，作为改造前对照。
2. 从父 POM 的 modules 中去掉 `gateway`。
3. 移除 admin、project、aggregation 中的 Nacos Discovery、OpenFeign、LoadBalancer 依赖。
4. 如果保留 Sentinel 限流，将 `spring-cloud-starter-alibaba-sentinel` 换成独立的 `sentinel-core` 和注解切面依赖；不保留时直接删除。
5. 删除或停用 `@EnableDiscoveryClient`、`@EnableFeignClients`。
6. 让 admin 直接注入并调用 project 的 `ShortLinkService` 等本地 Bean。
7. 将原网关的 token 校验逻辑迁移到 admin/aggregation 的 Servlet Filter 或 Interceptor。
8. 保留 `UserContext`，确保 project 内仍能获得当前用户。
9. 聚合应用统一使用 8003 作为后端端口。
10. 前端 Vite 代理从 8000 改为 8003。
11. 验证构建产物只需要一个可执行 Spring Boot Jar。

这不是“把 Spring Cloud 注解删掉”这么简单。要验证登录、用户归属校验、创建、跳转和统计都仍然正常。

### 操作步骤

1. 检查 Java、Maven 和 Node 版本。
2. 创建 MySQL `link` 数据库。
3. 导入 [link.sql](../../resources/database/link.sql)。
4. 导入 [link-data.sql](../../resources/database/link-data.sql)。
5. 启动 Redis，验证 `PING` 返回 `PONG`。
6. 检查 `aggregation` 使用的 ShardingSphere 数据库账号。
7. 使用 JDK 17 构建后端。
8. 只启动 `shortlink-aggregation`。
9. 启动管理端，或直接访问聚合应用 8003 的 HTTP 接口。
10. 使用默认账号 `admin/admin123456` 登录。

### 必做实验

#### E1：创建并访问短链

记录：

- 请求 URL 和请求体。
- 返回的短链。
- `t_link_n` 中的记录。
- `t_link_goto_n` 中的记录。
- `short-link:goto:*` 缓存。
- 302 响应头中的 `Location`。

#### E2：缓存回源

1. 删除短链缓存。
2. 再次访问短链。
3. 确认数据库被查询。
4. 确认缓存重新写入。

#### E3：无效短码

1. 请求不存在的短码。
2. 记录布隆过滤结果。
3. 记录 not-found 跳转。

#### E4：统计消息

1. 访问存在的短链。
2. 检查 Redis Stream。
3. 等待消费者执行。
4. 检查 `t_link`、`t_link_stats_today` 和维度统计表。

### 产物

- `docs/ownership/work/00-runbook.md`
- 启动命令和端口。
- 四条实验的请求、响应和关键日志。
- 改造前创建、跳转、统计三张时序图。

### 通过标准

- 三个请求场景可重复运行。
- 能解释每个 Redis Key 的含义。
- 能指出两次数据库查询分别访问哪张表。
- 能说明当前为什么使用 Redis Stream。

### 常见阻塞

- MySQL 密码和配置文件不一致。
- Redis 版本低于 5。
- 仍残留 `@FeignClient` 或 Nacos 依赖，导致单体改造未彻底完成。
- 前端仍代理到原 Gateway 的 8000 端口。
- 前端 Node 版本不兼容。

遇到问题时先保存日志，不要直接换方案。

## 5. 阶段 1：系统架构与请求入口

### 目标

不看业务细节，也能说明请求从哪来、经过哪个模块、最终写了哪些存储。

### 阅读与源码

- 阅读[什么是 SaaS 短链接](https://www.yuque.com/magestack/shortlink/dw576pf7huby4n1b)、[请你介绍一下短链接项目？](https://www.yuque.com/magestack/shortlink/uni1qqmt2dukdgnx)、[项目包目录介绍](https://www.yuque.com/magestack/shortlink/qgp6exxm7plz367y)。
- 阅读[如何创建聚合服务？](https://www.yuque.com/magestack/shortlink/agny0xvi1omrpd06)，只吸收“模块装入同一进程”的思路。
- [Spring Cloud Gateway](https://www.yuque.com/magestack/shortlink/clx8v8i9muusarct)、[微服务架构改造](https://www.yuque.com/magestack/shortlink/od5gbxhbp3e868qm)、[引入网关后如何访问中台](https://www.yuque.com/magestack/shortlink/sa295chmg31skate)仅作为改造前对照，选读。
- 查看 [AggregationServiceApplication.java](../../aggregation/src/main/java/com/nageoffer/shortlink/aggregation/AggregationServiceApplication.java)。
- 查看 admin 当前的 [ShortLinkActualRemoteService.java](../../admin/src/main/java/com/nageoffer/shortlink/admin/remote/ShortLinkActualRemoteService.java)，最终将其替换为本地 Service 调用。
- 查看原 [TokenValidateGatewayFilterFactory.java](../../gateway/src/main/java/com/nageoffer/shortlink/gateway/filter/TokenValidateGatewayFilterFactory.java)，将其逻辑迁移到应用中。

### 操作

1. 画出改造前：Client -> Gateway -> admin/project -> Nacos/MySQL/Redis。
2. 画出最终结构：Client -> 单个 aggregation Spring Boot 应用 -> MySQL/Redis/RocketMQ。
3. 标出应用内部的 admin、project 和公共模块边界。
4. 标出外部 `/api/short-link/admin/v1/*` 与 project `/api/short-link/v1/*` 的职责区别。
5. 说明 admin 如何通过本地 Service 调用 project。
6. 说明登录 token 如何从 Servlet Filter/Interceptor 写入 `UserContext`。
7. 说明无 Spring Cloud 时应用如何水平扩容。

### 自测

- 为什么本项目不需要微服务？
- 模块化单体和“所有代码写在一个包”有什么区别？
- 聚合后 admin 和 project 的代码边界是否消失？
- 去掉 Feign 后，内部调用失败模型发生了什么变化？
- 登录鉴权如何从 Gateway 迁移到应用内部？
- 单体应用如何水平扩容？
- 什么条件下才值得把 project 拆成独立服务？

### 产物

- 一张模块架构图。
- 一张 token 鉴权流程图。
- `docs/ownership/work/01-architecture.md`。

## 6. 阶段 2：数据模型与分片路由

### 目标

能根据一次请求判断会访问哪张逻辑表和哪个物理分片。

### 阅读与源码

- 阅读[短链接数据库分片键是如何考虑的？](https://www.yuque.com/magestack/shortlink/uk47ps52x973q1rc)、[短链接项目有多少数据？如何解决海量数据存储？](https://www.yuque.com/magestack/shortlink/yskw4mocms2xez6b)、[用户分库分表](https://www.yuque.com/magestack/shortlink/hfom1h7tguh9cfgd)。
- 阅读[不同分组下创建时能保障短链唯一么？](https://www.yuque.com/magestack/shortlink/nr8ze37cfzxpdxui)、[如何应对某个用户创建过多短链接导致数据倾斜问题？](https://www.yuque.com/magestack/shortlink/mzweqhfgcdg1lzg9)。
- 查看三份 ShardingSphere 配置。
- 查看 `ShortLinkDO`、`ShortLinkGotoDO`、`GroupDO`、`UserDO`。
- 查看 [LinkMapper.xml](../../project/src/main/resources/mapper/LinkMapper.xml)。

### 操作

1. 列出每个逻辑表的 16 个真实表名。
2. 写出三个分片键：
   - `t_link`：`gid`
   - `t_link_goto`：`full_short_url`
   - `t_user`、`t_group`：`username`
3. 给定 `gid`，手工计算 `HASH_MOD(16)` 下标。
4. 打开 SQL 日志，观察 ShardingSphere 改写后的 SQL。
5. 记录一次跳转中的查询顺序：

```text
t_link_goto -> gid -> t_link_n
```

6. 说明后台分页为什么必须带 `gid`。
7. 说明当前是“单库多表”，不是完整分库。

### 实验

#### E5：跨分组短码唯一性

1. 创建两个不同分组。
2. 模拟生成相同短码。
3. 验证 `t_link_goto` 的全局唯一索引拦截。
4. 解释为什么 `t_link` 单表唯一索引不够。

### 产物

- 分片路由表。
- 一段真实 SQL 日志。
- `docs/ownership/work/02-data-routing.md`。

### 通过标准

- 能说清“读扩散”是如何发生的。
- 能解释路由表为什么必须存在。
- 能回答新增短链、跳转、分页三类查询分别如何路由。
- 能说明数据倾斜的两种处理办法。

## 7. 阶段 3：短链创建与唯一性

### 目标

完整掌握从长链接到两张数据库表、缓存和布隆过滤器的创建流程。

### 阅读与源码

- 阅读[SaaS 短链接核心逻辑之创建短链接](https://www.yuque.com/magestack/shortlink/dzmv9lkyagoatx1g)、[短链接哈希算法生成冲突问题如何解决？](https://www.yuque.com/magestack/shortlink/gtynuzy7sy25f6vv)。
- 阅读[短链接新增重复问题答疑](https://www.yuque.com/magestack/shortlink/cr4gur8z1w0m5hyg)、[为什么说布隆过滤器性能远胜于分布式锁？](https://www.yuque.com/magestack/shortlink/wkn5zsc3clsrnva9)。
- 阅读[如果布隆过滤器挂了，里边存的数据全丢失了，怎么恢复呢？](https://www.yuque.com/magestack/shortlink/bti8re86lpo4s80x)、[删除短链接后，布隆过滤器如何删除？](https://www.yuque.com/magestack/shortlink/xwl6xbsh7ngq21bu)。
- 查看 [ShortLinkServiceImpl.java](../../project/src/main/java/com/nageoffer/shortlink/project/service/impl/ShortLinkServiceImpl.java) 中的 `createShortLink`、`createShortLinkByLock`、`generateSuffix`、`generateSuffixByLock`。
- 查看 [HashUtil.java](../../project/src/main/java/com/nageoffer/shortlink/project/toolkit/HashUtil.java)、[LinkUtil.java](../../project/src/main/java/com/nageoffer/shortlink/project/toolkit/LinkUtil.java)、[RBloomFilterConfiguration.java](../../project/src/main/java/com/nageoffer/shortlink/project/config/RBloomFilterConfiguration.java)。

### 操作

1. 写出短码生成步骤：MurmurHash -> 十进制 -> Base62。
2. 解释为什么拼接 UUID。
3. 解释为什么最多重试 10 次。
4. 对比“布隆过滤器创建”和“分布式锁创建”两条路径。
5. 解释布隆过滤器的误判方向。
6. 解释数据库唯一索引如何兜底。
7. 解释 Redis 持久化失败导致布隆数据丢失时会发生什么。

### 关键缺陷分析

记录当前流程：

```text
insert t_link
insert t_link_goto
write Redis cache
add Bloom
```

回答：

- 第二张表插入失败时，第一张表是否残留？
- 数据库回滚后，缓存或布隆过滤器是否可能已经写入？
- 缓存写失败是否应该回滚数据库？
- 一个本地事务能否覆盖当前同库分表？

本阶段只分析，不急着改代码。正式修改放在阶段 8。

### 自测

1. 为什么不用 MD5 或 SHA？
2. Base62 六位最多能表示多少组合？
3. 为什么不同输入可能生成相同短码？
4. 布隆过滤器返回“存在”为什么不能直接当作数据库一定存在？
5. 为什么不使用 Redis Set 保存所有短码？
6. 删除短链后为什么不删 Bloom 元素？
7. 如果必须复用已删除短码，需要怎么做？
8. 创建流程为什么使用 UUID 而不是时间戳？

### 产物

- 创建时序图。
- 两条创建路径对比。
- `docs/ownership/work/03-create-link.md`。

## 8. 阶段 4：跳转、缓存与访问统计入口

### 目标

掌握项目最高频的读取链路，并理解每个缓存异常处理从哪里触发。

### 阅读与源码

- 阅读 [短链接跳转](https://www.yuque.com/magestack/shortlink/oqhybd4hxkhmzf03)。
- 阅读 [短链接是如何跳转长链接？](https://www.yuque.com/magestack/shortlink/qkhruuy6cgq3vyp2)。
- 阅读 [SaaS 短链接核心逻辑之跳转短链接](https://www.yuque.com/magestack/shortlink/nfmabtb15dmhmknf)。
- 阅读 [项目中短链接缓存预热是怎么做的？](https://www.yuque.com/magestack/shortlink/pp6yiowgd2buih7l)。
- 阅读 [如何防止大量空缓存查询数据库？](https://www.yuque.com/magestack/shortlink/ynk106h7p4x93xdp)。
- 阅读 [缓存击穿用 lock 还是 tryLock？](https://www.yuque.com/magestack/shortlink/quqppkbr2gl0gr7r)。
- 阅读 [判断短链接是否存在为什么不使用 Set 结构？](https://www.yuque.com/magestack/shortlink/phmyy2gwzqbiiimm)。
- 阅读 [短链接不存在重定向](https://www.yuque.com/magestack/shortlink/rqvaf8l9n9oslb87)。
- 查看 [ShortLinkServiceImpl.java](../../project/src/main/java/com/nageoffer/shortlink/project/service/impl/ShortLinkServiceImpl.java) 中的 `restoreUrl`、`buildLinkStatsRecordAndSetUser`。
- 查看 [RedisKeyConstant.java](../../project/src/main/java/com/nageoffer/shortlink/project/common/constant/RedisKeyConstant.java) 和 [RBloomFilterConfiguration.java](../../project/src/main/java/com/nageoffer/shortlink/project/config/RBloomFilterConfiguration.java)。

推荐阅读顺序：

1. 先读 [短链接跳转](https://www.yuque.com/magestack/shortlink/oqhybd4hxkhmzf03)，建立 302 和缓存问题的整体印象。
2. 再读 [短链接是如何跳转长链接？](https://www.yuque.com/magestack/shortlink/qkhruuy6cgq3vyp2)，掌握路由表、缓存击穿和缓存穿透。
3. 接着读 [项目中短链接缓存预热是怎么做的？](https://www.yuque.com/magestack/shortlink/pp6yiowgd2buih7l)，理解创建后立即写缓存。
4. 读 [如何防止大量空缓存查询数据库？](https://www.yuque.com/magestack/shortlink/ynk106h7p4x93xdp)，掌握锁内二次检查。
5. 读 [缓存击穿用 lock 还是 tryLock？](https://www.yuque.com/magestack/shortlink/quqppkbr2gl0gr7r)，形成并发等待与快速失败的取舍答案。
6. 读 [为什么说布隆过滤器性能远胜于分布式锁？](https://www.yuque.com/magestack/shortlink/wkn5zsc3clsrnva9) 和 [判断短链接是否存在为什么不使用 Set 结构？](https://www.yuque.com/magestack/shortlink/phmyy2gwzqbiiimm)，补齐布隆过滤器选型。
7. 最后读 [短链接不存在重定向](https://www.yuque.com/magestack/shortlink/rqvaf8l9n9oslb87)，完成异常分支实验。

阅读要求：

- 每读完一篇，在 `docs/ownership/work/04-redirect-cache.md` 中记录“解决什么问题、对应哪段代码、可能被问什么”。
- 文档中的流程和当前源码不一致时以源码为准。
- 不要在自己的简历中写“把短链接从缓存跳转到数据库”；短链业务是“根据短码查询原始长链并执行 302 重定向”。

### 操作

1. 逐行写出缓存命中流程。
2. 写出缓存未命中流程。
3. 写出布隆过滤器拒绝流程。
4. 写出空值缓存命中流程。
5. 写出加锁、锁内二次查缓存、查数据库、回填缓存流程。
6. 记录 302 与 301 的差别。
7. 解释为什么不应压测自动跟随重定向。

### 实验

#### E2：正常缓存命中和回源

1. 第一次访问，记录回源。
2. 第二次访问，记录命中。
3. 删除缓存，再访问。

#### E3：无效短码

1. 请求不存在短码。
2. 验证 Bloom 拒绝。
3. 验证 not-found 页面。

#### E6：空值缓存

1. 构造 Bloom 假阳性或数据库不存在场景。
2. 确认空值 Key 写入。
3. 第二次请求不再查询数据库。

### 自测

- 缓存穿透、缓存击穿和缓存雪崩分别是什么？
- 为什么项目中同时有布隆过滤器和空值缓存？
- 为什么获取锁后还要再次查缓存？
- 为什么锁内先查正常缓存，再查空值缓存？
- `lock` 和 `tryLock` 对用户分别意味着什么？
- 布隆过滤器假阳性如何最终返回正确结果？
- Redis 宕机时当前短链跳转能否继续工作？

### 产物

- 跳转时序图。
- 三个 Redis Key 的状态变化。
- `docs/ownership/work/04-redirect-cache.md`。

## 9. 阶段 5：一致性、回收站与分组迁移

### 目标

理解数据库、缓存和统计表在修改场景下如何保持一致。

### 阅读与源码

- 阅读[短链接如何保障缓存和数据库一致性？](https://www.yuque.com/magestack/shortlink/mc757btg8mqsgg2u)、[项目常见问题答疑](https://www.yuque.com/magestack/shortlink/wmzthf36yylsfwdb)。
- 阅读[为什么短链接修改和监控需要读写锁？](https://www.yuque.com/magestack/shortlink/qc84v8riva6bwrn6)、[为什么监控表要加上 Gid？不加的话是否就不存在读写锁？](https://www.yuque.com/magestack/shortlink/yluyfae55b5rsuzn)。
- 阅读[重构短链接分组监控以及其他优化](https://www.yuque.com/magestack/shortlink/xgn4le5u56ncz7ux)、[队列消费时读取最新 Gid](https://www.yuque.com/magestack/shortlink/okds68pgllzr1qd4)。
- 阅读[短链接编辑](https://www.yuque.com/magestack/shortlink/ynnzncmt53gd7yts)、[回收站管理](https://www.yuque.com/magestack/shortlink/rmv9kbockv4383sg)。
- 查看 [ShortLinkServiceImpl.java](../../project/src/main/java/com/nageoffer/shortlink/project/service/impl/ShortLinkServiceImpl.java) 的 `updateShortLink`、[RecycleBinServiceImpl.java](../../project/src/main/java/com/nageoffer/shortlink/project/service/impl/RecycleBinServiceImpl.java) 和 [ShortLinkStatsSaveConsumer.java](../../project/src/main/java/com/nageoffer/shortlink/project/mq/consumer/ShortLinkStatsSaveConsumer.java)。

### 操作

1. 修改原链接，观察 DB 更新和缓存删除顺序。
2. 修改有效期，观察 TTL 或空值缓存变化。
3. 移入回收站，访问旧短链。
4. 恢复短链，验证空值缓存被清理。
5. 修改分组，观察 `t_link` 软删除与重新插入。
6. 观察路由表的删除和重新插入。
7. 白板复现旧 Gid 统计错表问题。

### 必须理解

- “先更新数据库，再删除缓存”的一致性窗口。
- 缓存删除失败时的补偿问题。
- 为什么回收站操作和回源请求可能重新写入旧缓存。
- 为什么分组迁移需要写锁。
- 为什么统计消费者只需要读锁。
- 为什么统计消费时要重新查询最新 `gid`。

### 自测

1. 延迟双删是否绝对可靠？
2. Canal 监听 Binlog 方案解决了什么？
3. 读写锁为什么比普通分布式锁吞吐量高？
4. 当前 `updateShortLink` 的多步数据库操作是否在同一事务？
5. 本地事务能否解决跨数据库写入？

### 产物

- 一致性时序图。
- 旧 Gid 并发事故推演。
- `docs/ownership/work/05-consistency-locking.md`。

## 10. 阶段 6：将 Redis Stream 替换为 RocketMQ

### 目标

完成第一项个人改造，使统计消息真正通过 RocketMQ 流转。

### 阅读与源码

- 阅读[Redis Stream 削峰短链接监控功能](https://www.yuque.com/magestack/shortlink/gkah780c4iyez1nv)、[Redis Stream 消息队列问题答疑](https://www.yuque.com/magestack/shortlink/nsy6m0so43a99mni)。
- 阅读[消息队列为什么选用 RocketMQ？](https://www.yuque.com/magestack/shortlink/wg4ka17q9b8g3q4y)、[RocketMQ 改造消息队列削峰功能](https://www.yuque.com/magestack/shortlink/ztxadu8cwm1bq98d)。
- 阅读[消息队列重复消费问题如何解决？](https://www.yuque.com/magestack/shortlink/cgvt54yl6bdlrslm)。
- 查看当前 [ShortLinkStatsSaveProducer.java](../../project/src/main/java/com/nageoffer/shortlink/project/mq/producer/ShortLinkStatsSaveProducer.java)、[ShortLinkStatsSaveConsumer.java](../../project/src/main/java/com/nageoffer/shortlink/project/mq/consumer/ShortLinkStatsSaveConsumer.java)、[RedisStreamConfiguration.java](../../project/src/main/java/com/nageoffer/shortlink/project/config/RedisStreamConfiguration.java) 和 [MessageQueueIdempotentHandler.java](../../project/src/main/java/com/nageoffer/shortlink/project/mq/idempotent/MessageQueueIdempotentHandler.java)。

### 改造前检查

1. 确认当前统计事件包含哪些字段。
2. 确认消息何时产生。
3. 确认消费者更新哪些表。
4. 确认当前 ACK、幂等和异常处理行为。
5. 保存 Redis Stream 消费基线。

### 实施任务

1. 选择与 Spring Boot 3 兼容的 RocketMQ starter，并验证版本。
2. 配置 NameServer、Producer Group、Consumer Group 和 Topic。
3. 生成稳定 `eventId`，将其设为 RocketMQ Message Key。
4. 实现 Producer。
5. 实现 Consumer。
6. 将统计事件投递切换到 RocketMQ。
7. 保留配置开关，和 Redis Stream 做一次结果对照。
8. 对照通过后把 RocketMQ 设为默认通道。

### 实验

#### E4：RocketMQ 正常消费

- 访问短链。
- 检查 Topic 有消息。
- 检查 Consumer Group 有消费记录。
- 检查统计表更新。

#### E5：消费停止与恢复

- 停止 Consumer。
- 访问短链制造积压。
- 恢复 Consumer。
- 检查积压清空和统计最终一致。

#### E10：RocketMQ 不可用

- 停止 NameServer 或 Broker。
- 访问短链。
- 验证用户仍能跳转。
- 验证发送失败有日志和指标。

### 自测

- 为什么统计适合异步，而短链解析不能异步？
- 为什么先使用普通消息，不用事务消息？
- 异步发送失败后统计如何补偿？
- Topic、Tag、Key、Queue 分别是什么？
- 消费组如何分配队列？
- 消息积压从哪里观察？
- RocketMQ 和 Kafka 的选型差异是什么？

### 产物

- 改造前后消息链路图。
- Producer 与 Consumer 代码。
- RocketMQ 消息截图或日志。
- `docs/ownership/work/06-rocketmq.md`。

## 11. 阶段 7：数据库级消费幂等

### 目标

在 RocketMQ 至少一次投递语义下，保证重复消息不会重复增加 PV、UV、UIP。

### 实施任务

1. 新增 `t_link_stats_event` 表和实体。
2. 为 `eventId` 建立主键或唯一索引。
3. 消费者在本地事务内先插入事件记录。
4. 唯一键冲突时直接确认消息。
5. 插入成功后更新聚合统计。
6. Redis 幂等状态保留为快速过滤层。
7. 统计事务提交后再更新 Redis 完成标记。

### 实验

#### E6：重复投递

- 人工发送两条相同 `eventId` 的消息。
- 检查统计只增加一次。

#### E7：Redis 状态失效

- 清空 Redis 幂等 Key。
- 再次投递相同事件。
- 检查数据库唯一键仍然拦住重复统计。

#### 消费成功但未 ACK

- 在统计事务提交后、ACK 前注入异常。
- 等待 RocketMQ 重投。
- 验证数据库效果仍然只有一份。

### 自测

- 为什么 Redis 幂等 Key 不足以实现最终幂等？
- 为什么事件唯一键和统计更新必须处于同一事务？
- 唯一键冲突应该 ACK 还是重试？
- 当前方案是否保证“消息只投递一次”？
- 如果后续拆库，唯一键和统计更新如何保证原子性？
- Outbox、事务消息和本地消息表分别解决什么问题？

### 产物

- 事件表 SQL。
- 幂等消费代码。
- 三次重复投递实验记录。
- `docs/ownership/work/07-idempotency.md`。

## 12. 阶段 8：双表事务与事务后缓存

### 目标

完成第二项个人改造，解决短链创建和修改的真实一致性缺陷。

### 实施任务

1. 创建短链时，将 `t_link` 和 `t_link_goto` 写入放入同一事务。
2. 加锁创建路径采用相同规则。
3. 修改和分组迁移同样增加事务边界。
4. 缓存和布隆过滤器写入移动到 `afterCommit`。
5. 缓存失败只记录指标和日志，不回滚数据库。
6. 为创建、更新和历史缓存清除分别补测试。

### 实验

#### E8：第二次写入失败

- 让 `t_link_goto` 插入失败。
- 检查 `t_link` 是否回滚。
- 检查 Redis 和 Bloom 是否未写入。

#### E9：缓存失败

- 让数据库事务成功。
- 让 Redis 写失败。
- 检查数据库记录存在。
- 再次访问时验证可以从数据库回源。

#### 修改分组失败

- 模拟路由表更新失败。
- 验证业务表迁移是否回滚。
- 检查锁释放和缓存状态。

### 自测

- 为什么数据库唯一索引不能解决双表半成功？
- 为什么缓存不应该放在数据库事务内？
- 事务提交后更新缓存失败怎么办？
- `@Transactional` 在同类方法自调用时是否生效？
- ShardingSphere 单库多表能否使用本地事务？
- 未来拆库后如何替换当前方案？

### 产物

- 事务改造代码。
- 失败注入测试。
- 缓存失败实验。
- `docs/ownership/work/08-transaction-cache.md`。

## 13. 阶段 9：可观测性

### 目标

让系统能回答“发生了什么、为什么发生、影响多大”。

### 指标设计

至少新增：

```text
shortlink_redirect_total{result="cache_hit|db_reload|bloom_reject|not_found|error"}
shortlink_redirect_duration
shortlink_cache_load_total{result="success|failure"}
shortlink_stats_publish_total{result="success|failure"}
shortlink_stats_consume_total{result="success|duplicate|retry|dead_letter"}
shortlink_stats_consume_duration
```

### 任务

1. 接入 Micrometer 与 Prometheus 端点。
2. 为跳转结果和耗时加指标。
3. 为缓存回源加指标。
4. 为 MQ 发送成功、失败加回调指标。
5. 为消费成功、重复、重试和死信加指标。
6. 用日志关联 `eventId`、`fullShortUrl` 和 `gid`。
7. 给指标设计展示方式，不一定需要完整 Grafana 大屏。

### 实验

- 正常缓存命中。
- 缓存回源。
- 无效短码。
- MQ 发送失败。
- 重复消息。
- 双重表回滚。

每个实验都应改变至少一个指标。

### 自测

- Counter 和 Gauge 有什么区别？
- 为什么 P99 比平均值更适合发现长尾？
- 指标标签为什么不能随便使用高基数字段？
- 只能看 CPU 为什么不足以定位缓存问题？

### 产物

- `/actuator/prometheus` 指标截图。
- 指标与实验对应表。
- `docs/ownership/work/09-observability.md`。

## 14. 阶段 10：压测、简历和面试

### 压测准备

1. 固定 JDK、JVM、MySQL、Redis 和应用部署。
2. 创建足够多的测试短链，避免测试数据碰撞。
3. 跳转测试关闭自动跟随重定向。
4. 创建和跳转分开测试。
5. Redis Stream 和 RocketMQ 版本使用相同机器和参数。
6. 记录预热、线程数、Ramp-up、循环数、持续时间。

### 必须记录

- QPS。
- 错误率。
- P50、P95、P99。
- CPU、内存。
- MySQL 连接池。
- Redis 命中率。
- RocketMQ 发送失败率、重试和积压。
- 测试过程中发现的主要瓶颈。

### 简历校准

逐字检查最终简历：

1. 每个技术名词是否能定位源码。
2. 每个动词是否由本人完成。
3. 每个性能数字是否能打开原始报告。
4. 每个“解决、保证、优化”是否有失败场景实验。
5. 是否清楚标注开源基础和个人二次开发。

### 面试表达

准备三个版本：

- 3 分钟：业务问题、主链路、个人改造、结果。
- 8 分钟：加入存储、消息、一致性和失败处理。
- 白板：从请求入口画到数据库、Redis、RocketMQ 和指标。

每条简历声明准备五层：

1. 是什么。
2. 为什么需要。
3. 如何实现。
4. 删除或故障会怎样。
5. 替代方案和个人证据。

### 模拟面试

按四轮进行：

1. 简历逐词追问。
2. RocketMQ 与幂等专项。
3. 缓存与分片专项。
4. 完整 45 分钟项目面。

每次模拟后只记录三类问题：

- 事实错误。
- 因果链缺失。
- 没有实验证据。

## 15. 实验记录模板

每个实验都使用相同模板：

```text
实验编号：
日期：
代码分支与 commit：
环境：
目标：
前置条件：
操作步骤：
预期结果：
实际结果：
关键日志：
数据库变化：
Redis/MQ/指标变化：
失败原因：
结论：
这个结果支持简历中的哪句话：
```

## 16. 阶段完成状态表

| 阶段 | 核心产出 | 完成 |
|---|---|---|
| 0 环境基线 | 正常创建、跳转和统计 | [ ] |
| 1 系统架构 | 部署图、鉴权图 | [ ] |
| 2 数据路由 | 分片推导、SQL 日志 | [ ] |
| 3 创建链路 | 创建时序图、缺陷分析 | [ ] |
| 4 跳转缓存 | 命中、回源、穿透实验 | [ ] |
| 5 一致性 | 修改、回收站、迁移、读写锁 | [ ] |
| 6 RocketMQ | 生产、消费、积压、失败 | [ ] |
| 7 幂等 | 重复投递只落库一次 | [ ] |
| 8 事务 | 双表回滚、事务后缓存 | [ ] |
| 9 观测 | 指标与实验对应 | [ ] |
| 10 面试 | 数据、简历、模拟面试 | [ ] |

## 17. 最终通过标准

1. 改造前基线可复现。
2. RocketMQ 替换是真实完成，不是只增加依赖。
3. 重试、死信、重复消费和发送失败都可演示。
4. 数据库幂等实验覆盖 Redis 缓存清空的情况。
5. 双表失败回滚和事务后缓存有自动化测试。
6. 指标能解释一次真实请求和一次故障。
7. 压测数字来自本人环境。
8. 简历没有虚构原创范围或未测得指标。
9. 能连续回答 30 个以上追问。
10. 能在 45 分钟模拟面试中保持回答有代码、因果和证据。

