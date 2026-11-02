# 短链接项目面试学习路线

## 1. 路线目标

本路线只服务于一个目标：面对面试官围绕简历项目经历提出的连续追问，能够给出有业务背景、有设计理由、有验证证据、知道边界的回答。

学习主线直接对应目标简历：

| 面试主题 | 简历信号 | 最终证据 |
|---|---|---|
| 1. 核心业务与请求链路 | SaaS 短链接平台、创建、跳转和统计 | 创建和访问两条业务链路图 |
| 2. 分片与跳转路由 | ShardingSphere、`gid`、跳转路由表 | 路由推导和真实 SQL |
| 3. 短链创建与唯一性 | 短码唯一、Bloom Filter | 创建流程、冲突处理和唯一性证据 |
| 4. 跳转与缓存保护 | Redis、空值缓存、双重检查、Redisson | 命中、回源、穿透和击穿实验 |
| 5. 一致性与事务 | 读写锁、删缓存、事务后更新 | 修改、迁移、回滚和缓存失败证据 |
| 6. 消息可靠性与幂等 | RocketMQ、重试、死信、数据库唯一键 | 积压、故障、重复投递实验结果 |
| 7. 指标与性能证明 | Micrometer、JMeter、P99 | 指标变化表和压测原始报告 |

阶段 0 的运行基线已经完成，不再作为学习单元重复执行。当前学习单位是上表中的七个面试主题。

配套文档：

- 技术方案：[01-upgrade-design.md](01-upgrade-design.md)
- 目标简历：[02-resume-target.md](02-resume-target.md)
- 全部教学文章索引：[00-master-plan.md](00-master-plan.md)

## 2. 学习规则

### 2.1 问题从简历出发

每个单元必须先看“面试官核心问题”和“后续追问”，再阅读源码和做实验。

面试问题遵守以下约束：

- 起点必须来自简历中的业务、技术或结果声明。
- 不主动使用面试官看不到的内部模块名、类名和方法名。
- 问题从用户可见现象开始，再进入设计选择、技术机制和失败边界。
- 每个单元最多保留 5 个主问题，其他问题只在被追问时补充。
- 核心问题只能使用简历正文中已经出现的名词。
- 后续追问只能承接上一轮回答，由候选人刚说出的内容自然展开，不能突然切换到其他模块。

答案统一按“结论 -> 原因 -> 证据 -> 边界”组织。

### 2.2 源码只用于取证

源码不是学习目标本身。每个问题只追踪：

1. 控制该行为的关键代码段。
2. 一次真实日志、SQL、测试或指标。
3. 一个失败边界。

阅读表分为：

- **当前必读**：直接支撑本单元主问题，最多两篇。
- **追问备用**：出现具体追问时再读。
- **历史参考**：不进入任务和验收。

### 2.3 每单元只交付一个证据文件

证据文件固定包含：

```text
简历原句：
面试问题：
30 秒答案：
2 分钟答案：
源码位置：
实验证据：
失败边界：
不能夸大的地方：
```

只有文档、没有真实证据，不算完成。完成标准是能闭卷回答本单元全部主问题。

### 2.4 当前进度

- 阶段 0 已完成并提交：`910dddf`
- 主题 1：进行中
- 主题 2—7：未开始
- 当前没有 `01-architecture.md` 等待验收

## 3. 源码导航

以下源码名称用于定位证据，不作为面试问题中的术语。

| 用途 | 文件 |
|---|---|
| 单应用启动与包扫描 | [AggregationServiceApplication.java](C:/Users/刘晨·添/Desktop/rebuild/shortlink/aggregation/src/main/java/com/nageoffer/shortlink/aggregation/AggregationServiceApplication.java) |
| 管理端创建入口 | [ShortLinkController.java](C:/Users/刘晨·添/Desktop/rebuild/shortlink/admin/src/main/java/com/nageoffer/shortlink/admin/controller/ShortLinkController.java) |
| 短链创建、跳转与修改核心 | [ShortLinkServiceImpl.java](C:/Users/刘晨·添/Desktop/rebuild/shortlink/project/src/main/java/com/nageoffer/shortlink/project/service/impl/ShortLinkServiceImpl.java) |
| 公开访问入口 | [ShortLinkController.java](C:/Users/刘晨·添/Desktop/rebuild/shortlink/project/src/main/java/com/nageoffer/shortlink/project/controller/ShortLinkController.java) |
| 分片配置 | [shardingsphere-config-dev.yaml](C:/Users/刘晨·添/Desktop/rebuild/shortlink/aggregation/src/main/resources/shardingsphere-config-dev.yaml) |
| 分页 SQL | [LinkMapper.xml](C:/Users/刘晨·添/Desktop/rebuild/shortlink/project/src/main/resources/mapper/LinkMapper.xml) |
| 哈希生成 | [HashUtil.java](C:/Users/刘晨·添/Desktop/rebuild/shortlink/project/src/main/java/com/nageoffer/shortlink/project/toolkit/HashUtil.java) |
| Redis Key | [RedisKeyConstant.java](C:/Users/刘晨·添/Desktop/rebuild/shortlink/project/src/main/java/com/nageoffer/shortlink/project/common/constant/RedisKeyConstant.java) |
| Bloom Filter | [RBloomFilterConfiguration.java](C:/Users/刘晨·添/Desktop/rebuild/shortlink/project/src/main/java/com/nageoffer/shortlink/project/config/RBloomFilterConfiguration.java) |
| 当前统计生产 | [ShortLinkStatsSaveProducer.java](C:/Users/刘晨·添/Desktop/rebuild/shortlink/project/src/main/java/com/nageoffer/shortlink/project/mq/producer/ShortLinkStatsSaveProducer.java) |
| 当前统计消费 | [ShortLinkStatsSaveConsumer.java](C:/Users/刘晨·添/Desktop/rebuild/shortlink/project/src/main/java/com/nageoffer/shortlink/project/mq/consumer/ShortLinkStatsSaveConsumer.java) |

## 4. 阶段 0：运行基线

已完成并提交，commit 为 `910dddf`。

已满足：

- 只启动 aggregation 即可运行完整核心链路。
- 管理端请求在应用内调用短链核心能力。
- 登录、创建短链、302 跳转和统计 PV/UV/UIP 已完成端到端验证。
- 后端构建和前端生产构建通过。
- 运行手册见 [00-runbook.md](work/00-runbook.md)。

## 5. 主题 1：核心业务与请求链路

### 对应简历

“面向企业与个人的 SaaS 短链接管理平台，支持长链缩短、分组管理和访问分析，为营销投放提供分享、跳转和效果追踪能力。”

### 面试官核心问题

1. 系统整体提供哪些核心业务，请求从哪里进入？
2. 管理端创建短链、用户访问短链这两条主链路分别怎样流转？

### 后续追问

1. 创建和访问分别读写哪些存储？
2. 哪些处理是同步的，哪些处理是异步的？
3. 用户访问短链时，为什么不是由后端直接返回目标网页？
4. 创建和访问过程中，MySQL、Redis 和 RocketMQ 各自承担什么职责？

### 当前必读

- [什么是 SaaS 短链接](https://www.yuque.com/magestack/shortlink/dw576pf7huby4n1b)：只用于业务定位和项目介绍。
- [请你介绍一下短链接项目？](https://www.yuque.com/magestack/shortlink/uni1qqmt2dukdgnx)：建立业务主链路，不背具体实现。

### 追问备用

- [项目包目录介绍](https://www.yuque.com/magestack/shortlink/qgp6exxm7plz367y)
- [如何创建聚合服务？](https://www.yuque.com/magestack/shortlink/agny0xvi1omrpd06)：仅在追问代码部署形式时查看。

### 源码证据

- 单应用启动与包扫描。
- 管理端创建入口如何进入同一应用的短链核心能力。
- 公开短链如何进入 302 跳转入口。

### 必须验证

1. 画出“创建短链”业务链路：浏览器 -> HTTP -> 应用 -> MySQL/Redis。
2. 画出“访问短链”业务链路：浏览器 -> HTTP -> 应用 -> Redis/MySQL -> 302 -> Redis Stream。
3. 实际完成一次创建和访问，确认图中每个存储节点确实发生作用。
4. 标出创建和访问中哪些步骤同步完成、哪些统计步骤异步完成。

### 产物与通过标准

- `docs/ownership/work/01-architecture.md`
- 两张业务链路图
- 四张“面试问题 -> 简短答案 -> 证据”卡片
- 能脱离源码讲清两条主要请求链路
- 能说明每个环节读写什么、何时返回 302、统计何时落库

如果面试官主动根据“模块化单体”追问部署形式，简短回答：

> 当前所有业务能力运行在一个 Spring Boot 应用进程中，模块之间是本地方法调用；模块拆分主要用于约束代码依赖，不作为独立部署或性能优化。

### 历史参考

以下文章保留但不进入本主题任务和验收：

- [引入微服务网关组件 SpringCloud-Gateway](https://www.yuque.com/magestack/shortlink/clx8v8i9muusarct)
- [微服务架构改造](https://www.yuque.com/magestack/shortlink/od5gbxhbp3e868qm)
- [引入网关架构后如何访问中台？](https://www.yuque.com/magestack/shortlink/sa295chmg31skate)

## 6. 主题 2：分片与跳转路由

### 对应简历

“基于 ShardingSphere 将短链业务表按 gid 分片，并通过独立跳转路由表解决短码访问请求缺少分片键的问题。”

### 面试官核心问题

1. 短链数据增长到单表难以承载时，系统怎样扩展？
2. 为什么业务表按分组字段 `gid` 分片，而不是按短码或用户分片？

### 后续追问

1. 分片键和主键、索引分别是什么关系？
2. 用户访问时没有 `gid`，系统怎样找到对应短链？
3. 为什么需要独立跳转路由表？路由表为什么也要分片？
4. 后台查询没有分组条件时，为什么会产生读扩散？
5. 前面刚说业务表和路由表按不同键分片，那么创建短链时这两份数据怎样保证一致？

### 当前必读

- [短链接数据库分片键是如何考虑的？](https://www.yuque.com/magestack/shortlink/uk47ps52x973q1rc)
- [短链接项目有多少数据？如何解决海量数据存储？](https://www.yuque.com/magestack/shortlink/yskw4mocms2xez6b)

### 追问备用

- [不同分组下创建时能保障短链唯一么？](https://www.yuque.com/magestack/shortlink/nr8ze37cfzxpdxui)
- [如何应对某个用户创建过多短链接导致数据倾斜问题？](https://www.yuque.com/magestack/shortlink/mzweqhfgcdg1lzg9)
- [短链接分组模块](https://www.yuque.com/magestack/shortlink/gbgfewv2c2uvz4tm)
- [用户分库分表](https://www.yuque.com/magestack/shortlink/hfom1h7tguh9cfgd)

### 源码证据

- 分片配置中两类短链表的实际节点和分片键。
- 分页 SQL 中是否带分组条件。

### 必须验证

1. 从配置生成逻辑表到物理表的映射，并计算一个 `gid` 的路由下标。
2. 用测试短链观察公开访问如何找到分组和业务分片。
3. 截取一段创建 SQL 和一段跳转 SQL。
4. 用分页 SQL 说明缺少分组条件时的读扩散。

### 产物与通过标准

- `docs/ownership/work/02-sharding-routing.md`
- 一张“请求条件 -> 分片键 -> 物理表”的路由表
- 两段真实 SQL
- 五张问题答案卡片
- 能解释固定物理表、分组归属和全局唯一索引之间的关系

## 7. 主题 3：短链创建与唯一性

### 对应简历

项目介绍中的“短码唯一”，以及跳转缓存、Bloom Filter 和后续事务改造所需的创建主链路。

### 面试官核心问题

1. 管理端创建一条短链时，从用户提交到返回结果经历哪些环节？
2. 短码如何生成，为什么要增加随机性并处理冲突？

### 后续追问

1. 承接上一主题：业务数据和路由数据为什么要写在同一事务中？
2. 两个并发请求生成相同完整短链时，Bloom Filter、数据库唯一索引和事务分别起什么作用？
3. Bloom Filter 创建和分布式锁创建两种方式如何取舍？
4. 创建过程中数据库和缓存的顺序有什么风险？
5. 如果数据库提交成功，但 Redis 或 Bloom Filter 更新失败，系统怎样处理？

### 当前必读

- [短链接哈希算法生成冲突问题如何解决？](https://www.yuque.com/magestack/shortlink/gtynuzy7sy25f6vv)
- [不同分组下创建时能保障短链唯一么？](https://www.yuque.com/magestack/shortlink/nr8ze37cfzxpdxui)

### 追问备用

- [SaaS 短链接核心逻辑之创建短链接](https://www.yuque.com/magestack/shortlink/dzmv9lkyagoatx1g)
- [短链接新增重复问题答疑](https://www.yuque.com/magestack/shortlink/cr4gur8z1w0m5hyg)
- [为什么说布隆过滤器性能远胜于分布式锁？](https://www.yuque.com/magestack/shortlink/wkn5zsc3clsrnva9)
- [如果布隆过滤器挂了，里边存的数据全丢失了，怎么恢复呢？](https://www.yuque.com/magestack/shortlink/bti8re86lpo4s80x)
- [删除短链接后，布隆过滤器如何删除？](https://www.yuque.com/magestack/shortlink/xwl6xbsh7ngq21bu)

### 源码证据

- 短码生成与最多 10 次重试。
- 两类数据库写入和缓存、Bloom 写入顺序。
- 数据库唯一索引。

### 必须验证

1. 用一个长链接完成创建，记录短码、完整短链、数据库记录和缓存。
2. 解释 Bloom 预判、重试次数和数据库唯一索引分别解决哪一层问题。
3. 推演两个并发请求生成相同完整短链时的写入顺序。
4. 明确当前事务范围以及缓存、Bloom 仍在提交前执行的风险。

### 产物与通过标准

- `docs/ownership/work/03-creation-uniqueness.md`
- 创建短链流程图
- 两条创建路径对比表
- 五张问题答案卡片
- 能说明“候选短码”和“最终唯一”不是同一步

## 8. 主题 4：跳转与缓存保护

### 对应简历

“使用 Redis 缓存预热缩短首次访问路径，通过 Bloom Filter 拦截不存在的短码、空值缓存抑制重复无效查询，并结合双重判定和 Redisson 按短链加锁控制回源。”

### 面试官核心问题

1. 用户访问短链后，系统怎样把请求转到目标网页？
2. 为什么不能每次都查询数据库，Redis 缓存命中与未命中分别怎样处理？

### 后续追问

1. 正常短链、不存在的短链和已失效短链分别走哪些分支？
2. Bloom Filter 和空值缓存分别减少哪类无效数据库查询？
3. 热门短链缓存失效后，为什么需要 Redisson 锁和双重检查？
4. 获取锁后为什么还要再次查询正常缓存和空值缓存？
5. 加锁时选择阻塞等待还是快速失败，对用户等待和数据库压力有什么影响？

### 当前必读

- [短链接是如何跳转长链接？](https://www.yuque.com/magestack/shortlink/qkhruuy6cgq3vyp2)
- [项目中短链接缓存预热是怎么做的？](https://www.yuque.com/magestack/shortlink/pp6yiowgd2buih7l)

### 追问备用

- [短链接跳转](https://www.yuque.com/magestack/shortlink/oqhybd4hxkhmzf03)
- [SaaS 短链接核心逻辑之跳转短链接](https://www.yuque.com/magestack/shortlink/nfmabtb15dmhmknf)
- [如何防止大量空缓存查询数据库？](https://www.yuque.com/magestack/shortlink/ynk106h7p4x93xdp)
- [缓存击穿用 lock 还是 tryLock？](https://www.yuque.com/magestack/shortlink/quqppkbr2gl0gr7r)
- [判断短链接是否存在为什么不使用 Set 结构？](https://www.yuque.com/magestack/shortlink/phmyy2gwzqbiiimm)
- [短链接不存在重定向](https://www.yuque.com/magestack/shortlink/rqvaf8l9n9oslb87)

### 源码证据

- 跳转主链路中的缓存、Bloom、空值缓存、锁和双重检查顺序。
- 正常缓存 Key 和空值缓存 Key。

### 必须验证

1. 创建并访问测试短链，记录一次缓存命中和一次回源。
2. 请求不存在和已失效短链，观察拒绝与空值缓存分支。
3. 删除指定短链缓存后并发访问，确认锁内二次检查和单一回源。
4. 从源码解释 `lock`、`tryLock` 的用户体验取舍。

### 产物与通过标准

- `docs/ownership/work/04-redirect-cache.md`
- 跳转缓存流程图
- 命中、回源、无效和空值缓存四组结果
- 五张问题答案卡片
- 能区分缓存穿透、击穿和雪崩

## 9. 主题 5：一致性与事务

### 对应简历

“使用 Redisson 读写锁隔离分组迁移和统计自增；修改短链时先更新数据库再删除缓存，并在事务提交后更新缓存与 Bloom，避免双表和缓存不一致。”

### 面试官核心问题

1. 修改短链目标或迁移分组时，需要保证哪些数据一致？
2. 数据库与缓存之间怎样更新，为什么仍可能存在短暂不一致？

### 后续追问

1. 为什么采用先更新数据库再删除缓存，这个方案还留下什么窗口？
2. 分组迁移导致 `gid` 改变时，业务分片和路由关系怎样迁移？
3. 分组迁移与统计消费并发时，Redisson 读写锁分别保护什么？
4. 为什么统计消费要重新查询最新 `gid`，不能信任消息里的旧值？
5. 数据库成功但 Redis 或 Bloom 更新失败时怎样恢复？

### 当前必读

- [短链接如何保障缓存和数据库一致性？](https://www.yuque.com/magestack/shortlink/mc757btg8mqsgg2u)
- [为什么短链接修改和监控需要读写锁？](https://www.yuque.com/magestack/shortlink/qc84v8riva6bwrn6)

### 追问备用

- [项目常见问题答疑](https://www.yuque.com/magestack/shortlink/wmzthf36yylsfwdb)
- [短链接编辑](https://www.yuque.com/magestack/shortlink/ynnzncmt53gd7yts)
- [队列消费时读取最新 Gid](https://www.yuque.com/magestack/shortlink/okds68pgllzr1qd4)
- [为什么监控表要加上 Gid？不加的话是否就不存在读写锁？](https://www.yuque.com/magestack/shortlink/yluyfae55b5rsuzn)
- [重构短链接分组监控以及其他优化](https://www.yuque.com/magestack/shortlink/xgn4le5u56ncz7ux)
- [回收站管理](https://www.yuque.com/magestack/shortlink/rmv9kbockv4383sg)

### 源码证据

- 修改、分组迁移和统计消费路径。
- 事务边界、缓存删除位置和读写锁。

### 必须验证

1. 修改测试短链，验证数据库更新后缓存失效和重新回源。
2. 模拟数据库第二步写入失败，验证前一步回滚且无缓存副作用。
3. 模拟缓存写入失败，验证数据库保持正确并可回源。
4. 白板推演旧分组统计错表问题，验证读写锁和最新分组查询的职责。

### 产物与通过标准

- `docs/ownership/work/05-consistency-transactions.md`
- 修改短链一致性时序图
- 回滚和缓存失败测试结果
- 五张问题答案卡片
- 能解释数据库原子性、缓存最终恢复和分布式一致性边界

## 10. 主题 6：消息可靠性与幂等

### 对应简历

“使用 RocketMQ 异步接收点击事件，通过消费重试、死信队列和消息 Key 追踪降低同步统计落库压力；结合 Redis 状态和数据库事件唯一键保证重复投递不重复累加统计。”

### 面试官核心问题

1. 一次点击事件从产生、进入 RocketMQ 到统计落库，需要经过哪些环节？
2. 为什么使用异步消息，而不是在跳转请求中同步更新统计？

### 后续追问

1. RocketMQ 不可用或发送失败时，跳转和统计分别会怎样？
2. 消费失败、消息积压和重试分别怎样处理？
3. 为什么选择 RocketMQ，死信队列和 Message Key 分别解决什么问题？
4. 重复消息为什么不能只靠 Redis 去重，数据库层怎样兜底？
5. 事件记录、统计更新和消息确认为什么需要事务配合？
6. 消息重试后，怎样避免同一访问重复累加 PV、UV、UIP？

### 当前必读

- [消息队列为什么选用 RocketMQ？](https://www.yuque.com/magestack/shortlink/wg4ka17q9b8g3q4y)
- [消息队列重复消费问题如何解决？](https://www.yuque.com/magestack/shortlink/cgvt54yl6bdlrslm)

### 追问备用

- [Redis Stream 削峰短链接监控功能](https://www.yuque.com/magestack/shortlink/gkah780c4iyez1nv)
- [Redis Stream 消息队列问题答疑](https://www.yuque.com/magestack/shortlink/nsy6m0so43a99mni)
- [RocketMQ 改造消息队列削峰功能](https://www.yuque.com/magestack/shortlink/ztxadu8cwm1bq98d)

### 源码证据

- 点击事件产生位置和当前统计生产、消费链路。
- 消息事件契约和消费后的统计更新位置。
- 最终实现中的 RocketMQ 配置和数据库事件唯一键。

### 必须验证

1. 暂停消费者制造积压，恢复后确认统计追平。
2. 停止独立本地 Broker，确认跳转仍返回 302并记录发送失败。
3. 重复投递同一事件，确认统计只增加一次。
4. 删除缓存去重状态后重投，确认数据库唯一键仍能兜底。
5. 在事务提交后、ACK 前注入异常，确认重投不会重复增加统计。

### 产物与通过标准

- `docs/ownership/work/06-mq-idempotency.md`
- 一张异步统计与幂等流程图
- 积压、Broker 故障、重复投递三组证据
- 六张问题答案卡片
- 能解释至少一次投递、重试、死信和业务幂等

## 11. 主题 7：指标、压测与面试证据

### 对应简历

“使用 Micrometer 采集缓存命中、数据库回源、消息发送失败和重复消费指标，通过 JMeter 分接口压测。”

### 面试官核心问题

1. 系统上线后，怎样判断短链跳转变慢或统计异常？
2. 怎样证明项目性能不是主观感受，而是可重复、可追踪的结果？

### 后续追问

1. 怎样通过指标区分缓存、数据库和消息链路问题？
2. 实测吞吐、错误率和 P99 是多少，测试环境和请求模型是什么？
3. 压测中真正的瓶颈是什么，依据是什么？
4. 这些数据能证明什么，不能证明什么？

### 当前必读

- [短链接接口的并发量有多少？如何测试？](https://www.yuque.com/magestack/shortlink/mpls6grea86lr6le)
- [如何将短链接写到简历？](https://www.yuque.com/magestack/shortlink/hc2977cq3c9anm98)：只参考表达方式，不复制结论。

### 追问备用

- [优化监控跨时间异常以及方法命名](https://www.yuque.com/magestack/shortlink/paeiif40yadgm5bx)
- [短链接监控](https://www.yuque.com/magestack/shortlink/rmszctb2ut5hgyiq)
- [短链接监控之访问记录](https://www.yuque.com/magestack/shortlink/xh3zt223oy1l6s8z)
- [短链接监控之分页查询 PV、UV、UIP](https://www.yuque.com/magestack/shortlink/yw3wv8qf0hntuxlm)
- [短链接监控之访问设备](https://www.yuque.com/magestack/shortlink/bstgpxoaczg3tsed)
- [访问网络](https://www.yuque.com/magestack/shortlink/yx6s0ulxfa4bi65p)
- [浏览器](https://www.yuque.com/magestack/shortlink/nikindycga1kl162)
- [地区](https://www.yuque.com/magestack/shortlink/xdryhz4cmiyfhnrd)
- [短链接监控之 UV](https://www.yuque.com/magestack/shortlink/dval9zn8nq9fcko5)
- [系统稳定性之流量控制](https://www.yuque.com/magestack/shortlink/ilc82ibx11g4g1g2)
- [修复后管限流逻辑无限刷新问题](https://www.yuque.com/magestack/shortlink/kueaofibfkg8oymb)
- [敏感数据加密存储](https://www.yuque.com/magestack/shortlink/lokatkpe6hm1p2bt)
- [请你介绍一下短链接项目？](https://www.yuque.com/magestack/shortlink/uni1qqmt2dukdgnx)
- [什么是 SaaS 短链接](https://www.yuque.com/magestack/shortlink/dw576pf7huby4n1b)

### 必须验证

1. 实现跳转结果、耗时、消息发送和消费结果的最小指标集。
2. 触发缓存命中、回源、发送失败和重复消费，记录指标变化。
3. 固定环境，分别压测缓存命中和回源，记录 QPS、错误率、P50/P95/P99 和资源使用。
4. 保留 JMeter 原始报告，分析瓶颈并删除无法由数据支持的简历结论。

### 产物与通过标准

- `docs/ownership/work/07-observability-performance.md`
- 一张“业务现象 -> 指标变化 -> 日志定位”对应表
- JMeter 原始报告和环境说明
- 五张问题答案卡片
- 能说明指标、压测环境和结论边界

### 面试验收关卡

七个主题完成后，单独执行一次 45 分钟模拟面试，不另设学习阶段。

要求：

- 3 分钟项目介绍。
- 8 分钟架构和主链路。
- 分片、缓存、一致性、MQ、幂等专项追问。
- 白板画出创建、跳转、统计三条链路。
- 记录事实错误、因果链缺失和无证据结论。

## 12. 阶段状态

| 单元 | 核心产物 | 状态 |
|---|---|---|
| 0 运行基线 | 构建、启动和端到端验证 | 已完成，`910dddf` |
| 1 核心业务与请求链路 | 创建、跳转业务链路图 | 进行中 |
| 2 分片与跳转路由 | 路由表和 SQL | 未开始 |
| 3 创建与唯一性 | 创建流程和并发唯一性 | 未开始 |
| 4 跳转与缓存保护 | 缓存分支实验 | 未开始 |
| 5 一致性与事务 | 回滚和缓存一致性 | 未开始 |
| 6 消息可靠性与幂等 | MQ 与重复消费证据 | 进行中：RocketMQ 基础收发通过，业务 E2E 待验证 |
| 7 指标与性能 | 指标和 JMeter 报告 | 未开始 |

## 13. 最终通过标准

1. 每个主题都能从简历原句自然引出问题和回答。
2. 每个主问题都有源码、实验或指标证据。
3. 不把内部模块名、类名和方法名当作面试问题起点。
4. RocketMQ、幂等、事务和压测均在完成后才写入最终简历。
5. 能区分当前方案解决的问题和仍存在的局限。
6. 能在 45 分钟连续追问中保持回答有业务、有设计、有证据、有边界。
