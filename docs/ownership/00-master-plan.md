# 短链接项目最终执行计划

## 1. 最终目标

把开源短链接项目改造成一份有明确个人贡献、能通过大厂日常实习深挖面试的后端主项目。

最终成果必须同时满足：

- 系统可以本地运行和复现。
- 至少完成一项真实的可靠性改造。
- 简历中的每条技术声明都有代码、测试或指标证据。
- 能解释关键设计、失败场景、替代方案和当前局限。
- 能完成项目介绍、连续追问和模拟面试。

## 2. 唯一保留的三份正文

### 学习与执行路线

[03-learning-plan.md](03-learning-plan.md)

用途：按最终简历组织学习、编码、实验和模拟面试，决定每天做什么以及做到什么程度。

### 技术改造方案

[01-upgrade-design.md](01-upgrade-design.md)

用途：定义模块化单体、RocketMQ 统计通道、数据库幂等、事务后缓存更新、可观测性和故障测试的完整技术方案。

### 目标简历

[02-resume-target.md](02-resume-target.md)

用途：记录升级完成后要投递的项目经历、当前证据状态和禁止使用的表述。

三份文档的优先级：

1. 技术改造方案决定最终架构。
2. 学习路线决定执行顺序。
3. 目标简历决定面试表达和验收范围。

如果三者冲突，以已经实现并通过测试的代码为准，再同步修改三份文档。

## 3. 当前实现与最终目标

| 项目 | 当前仓库 | 最终目标 |
|---|---|---|
| 部署架构 | 已完成：单个 Spring Boot 聚合应用；Gateway 源码保留但不参与构建和部署 | 保持模块化单体 |
| 统计消息 | RocketMQ 代码已接入并作为默认通道，Redis Stream 保留配置切换 | RocketMQ |
| 消息可靠性 | 异步发送、消息 Key、消费异常重试与默认死信；业务 E2E 待验证 | 成功确认、失败重试、死信处理 |
| 消费幂等 | Redis Key，约 2 分钟 | Redis 快速去重 + 数据库事件唯一键 |
| 创建短链 | 普通创建和修改已有事务，但加锁创建、提交前缓存副作用和故障测试仍不完整 | 所有主要写路径事务一致，提交后更新缓存与 Bloom |
| 缓存时序 | 数据库操作后直接更新或删除 | 事务提交后更新或删除 |
| 可观测性 | Actuator 和 Prometheus 端点已具备，业务指标尚未实现 | 跳转、缓存、MQ、消费和死信指标 |
| 性能证明 | 尚未由本人复测 | JMeter 改造前后对比 |

## 4. 当前状态

当前进度：

- 阶段 0 已完成并提交，commit 为 `910dddf`。
- 面试主题 1“核心业务与请求链路”进行中：已讨论模块化背景和创建链路，尚未产出 `01-architecture.md`。
- 面试主题 2—7 尚未开始。

阶段 0 已完成：

- 71 篇教学文档已完整读取并缓存。
- 项目可在 JDK 17 下完成 Maven 构建。
- Redis 6379 可连接并返回 `PONG`。
- MySQL 3306 正在运行。
- 父 POM 只构建 `admin`、`project`、`aggregation`，`gateway` 不参与构建。
- 最终可执行 Jar 中不再包含 Spring Cloud、Nacos、OpenFeign 或 LoadBalancer。
- admin 通过 project 模块依赖和本地 Spring Bean 调用 project，不经过 HTTP。
- Gateway Token 校验已迁移到应用内 `TokenValidateFilter`。
- Sentinel 已改用独立 `sentinel-core` 和注解切面。
- 前端代理已指向 8003，生产构建已通过。
- MySQL 密码通过 `MYSQL_PASSWORD` 注入，ShardingSphere 连接参数支持环境变量。
- 统计日期边界、访问明细空指针和高德接口失败中断统计等问题已修复。
- 登录、创建短链、302 跳转及统计 PV/UV/UIP 已完成端到端验证。
- RocketMQ 5.3.2 本地 NameServer/Broker 已启动，统计 Topic 和消费组已创建。
- RocketMQ Spring Starter 2.3.6 已接入；异步生产、消息 Key 和监听消费冒烟测试通过。
- 运行手册和验证记录见 [00-runbook.md](work/00-runbook.md)。

后续尚未完成：

- 主题 1 的创建、跳转业务链路图和 `01-architecture.md`。
- 数据分片、创建、跳转缓存和一致性链路的独立实验记录。
- RocketMQ 完整业务端到端和故障场景尚未验证，等待 MySQL 测试凭据。
- 数据库事件幂等尚未实现。
- 双表事务和事务后缓存尚未实现。
- Micrometer 业务指标尚未实现。
- 自动化测试和 JMeter 数据尚不存在。
- 目标简历仍为草稿，不能直接投递。

## 5. 当前基线

- 当前分支：`feat/modular-monolith`
- 阶段 0 commit：`910dddf`
- JDK 17：`C:\Users\刘晨·添\.jdks\ms-17.0.18`
- Maven 聚合包：`aggregation/target/shortlink-aggregation.jar`
- MySQL：`127.0.0.1:3306`
- Redis：`127.0.0.1:6379`
- Nacos：最终方案不再需要
- 后端：`http://127.0.0.1:8003`
- 前端开发地址：`http://127.0.0.1:5173`
- 前端生产构建已通过，Vite `/api` 代理指向 8003
- Maven 缓存：`.m2repo/`，已忽略提交
- 教学文档缓存：`.cache/yuque/`，已忽略提交

## 6. 71 篇教学文档逐篇使用说明

执行顺序、每单元必读文章和验收标准以 [03-learning-plan.md](03-learning-plan.md) 的七个面试主题为准。下表中的数字沿用旧技术主题编号，仅用于文章检索，不再代表当前学习阶段。

优先级：

- **主读**：进入对应阶段时必须阅读并完成验证。
- **补读**：遇到相关问题或面试追问时阅读。
- **选读**：部署、历史问题或非简历主线，不阻塞改造。
- **参考**：只用于核对思路，不能代替源码和实验。

| # | 文档 | 阶段 | 用途与阅读方式 |
|---:|---|---|---|
| 1 | [Redis Stream削峰短链接监控功能](https://www.yuque.com/magestack/shortlink/gkah780c4iyez1nv) | 0、6 | 主读。先掌握改造前消息链路，再与 RocketMQ 方案对照。 |
| 2 | [如何学习SaaS短链接？](https://www.yuque.com/magestack/shortlink/ghnevbhm6ye70bzg) | 0 | 参考。只看学习方法和模块概览，不作为本轮执行顺序。 |
| 3 | [快速启动前端工程](https://www.yuque.com/magestack/shortlink/ednlexomn7lta1ln) | 0 | 补读。只参考管理端启动；最终代理地址改为 aggregation 的 8003。 |
| 4 | [快速启动后端工程](https://www.yuque.com/magestack/shortlink/fhp79exke7z9lfih) | 0 | 主读。采用 JDK、MySQL、Redis 和 aggregation 部分，跳过 Nacos、Gateway 与微服务拆分内容。 |
| 5 | [短链接哈希算法生成冲突问题如何解决？](https://www.yuque.com/magestack/shortlink/gtynuzy7sy25f6vv) | 3 | 主读。掌握 MurmurHash、Base62、UUID 拼接、碰撞重试和组合空间。 |
| 6 | [短链接如何保障缓存和数据库一致性？](https://www.yuque.com/magestack/shortlink/mc757btg8mqsgg2u) | 5 | 主读。掌握更新数据库后删除缓存、竞态窗口和失败补偿。 |
| 7 | [云服务器Linux安装Docker](https://www.yuque.com/magestack/shortlink/pf0ee9zezqdyzqui) | 部署 | 选读。只在需要 Linux/Docker 部署 RocketMQ 时使用。 |
| 8 | [RocketMQ改造消息队列削峰功能](https://www.yuque.com/magestack/shortlink/ztxadu8cwm1bq98d) | 6 | 主读。用于 Producer、Consumer 和 Spring Boot 3 适配参考，详细代码以本人最终实现为准。 |
| 9 | [项目常见问题答疑](https://www.yuque.com/magestack/shortlink/wmzthf36yylsfwdb) | 3、5 | 补读。重点看路由表冗余、回收站竞态和不同缓存异常的处理边界。 |
| 10 | [如何解决用户横向越权问题？](https://www.yuque.com/magestack/shortlink/mbehr8hlf2xs12yr) | 9 | 补读。掌握 gid 全局唯一和归属校验；将文中的 Feign 用户透传替换为本地 `UserContext`。 |
| 11 | [Redis Stream消息队列问题答疑](https://www.yuque.com/magestack/shortlink/nsy6m0so43a99mni) | 0、6 | 主读。理解单消费者线程、`cancelOnError` 和自动确认风险，用于说明迁移动机。 |
| 12 | [为什么短链接修改和监控需要读写锁？](https://www.yuque.com/magestack/shortlink/qc84v8riva6bwrn6) | 5 | 主读。必须能复现旧 gid 导致统计写错分片的并发过程。 |
| 13 | [短链接新增重复问题答疑](https://www.yuque.com/magestack/shortlink/cr4gur8z1w0m5hyg) | 3 | 主读。理解布隆过滤器误判方向、UUID 拼接与并发重复创建。 |
| 14 | [优化监控跨时间异常以及方法命名](https://www.yuque.com/magestack/shortlink/paeiif40yadgm5bx) | 9 | 补读。用于事件时间和幂等状态命名的细节追问。 |
| 15 | [SaaS短链接核心逻辑之监控短链接](https://www.yuque.com/magestack/shortlink/ogs8qepc33sl8w39) | 0、6 | 参考。作为监控链路目录，点击其中关键主题继续阅读。 |
| 16 | [SaaS短链接核心逻辑之跳转短链接](https://www.yuque.com/magestack/shortlink/nfmabtb15dmhmknf) | 4 | 参考。作为跳转主链路入口，配合源码逐段阅读。 |
| 17 | [短链接是如何跳转长链接？](https://www.yuque.com/magestack/shortlink/qkhruuy6cgq3vyp2) | 4 | 主读。完整掌握缓存击穿、穿透、空值缓存、双重检查和 302。 |
| 18 | [SaaS短链接核心逻辑之修改短链接](https://www.yuque.com/magestack/shortlink/tvwl66epzp0gac60) | 5 | 参考。作为修改链路入口，配合 `updateShortLink` 阅读。 |
| 19 | [SaaS短链接核心逻辑之创建短链接](https://www.yuque.com/magestack/shortlink/dzmv9lkyagoatx1g) | 3 | 参考。作为创建链路入口，配合 `createShortLink` 阅读。 |
| 20 | [为什么说布隆过滤器性能远胜于分布式锁？](https://www.yuque.com/magestack/shortlink/wkn5zsc3clsrnva9) | 3 | 主读。比较两种方案的锁粒度、DB 压力和适用场景，不能只背“快 6 倍”。 |
| 21 | [短链接接口的并发量有多少？如何测试？](https://www.yuque.com/magestack/shortlink/mpls6grea86lr6le) | 10 | 主读。用于 JMeter 场景、关闭重定向、QPS 与延迟指标设计。 |
| 22 | [为什么监控表要加上Gid？不加的话是否就不存在读写锁？](https://www.yuque.com/magestack/shortlink/yluyfae55b5rsuzn) | 5 | 补读。理解这是历史重构，最终以当前监控表结构为准。 |
| 23 | [修复后管限流逻辑无限刷新问题](https://www.yuque.com/magestack/shortlink/kueaofibfkg8oymb) | 9 | 选读。属于历史缺陷，可用来理解限流响应和前端重试问题。 |
| 24 | [如何防止大量空缓存查询数据库？](https://www.yuque.com/magestack/shortlink/ynk106h7p4x93xdp) | 4 | 主读。理解锁内检查空值缓存的顺序和网络 IO 取舍。 |
| 25 | [不同分组下创建时能保障短链唯一么？](https://www.yuque.com/magestack/shortlink/nr8ze37cfzxpdxui) | 2、3 | 主读。掌握 `t_link_goto` 全局唯一索引为何必要。 |
| 26 | [队列消费时读取最新Gid](https://www.yuque.com/magestack/shortlink/okds68pgllzr1qd4) | 5、7 | 主读。理解消息携带旧 gid 的风险，以及消费时重新查询的必要性。 |
| 27 | [缓存击穿用lock还是tryLock？](https://www.yuque.com/magestack/shortlink/quqppkbr2gl0gr7r) | 4 | 主读。重点练阻塞等待、快速失败、多节点本地锁和用户体验取舍。 |
| 28 | [重构短链接分组监控以及其他优化](https://www.yuque.com/magestack/shortlink/xgn4le5u56ncz7ux) | 5 | 主读。理解监控表去 gid、当天统计取消分表和冷热数据思路。 |
| 29 | [如何应对某个用户创建过多短链接导致数据倾斜问题？](https://www.yuque.com/magestack/shortlink/mzweqhfgcdg1lzg9) | 2 | 补读。回答高级用户造成单分片热点时的扩展方案。 |
| 30 | [如何将短链接写到简历？](https://www.yuque.com/magestack/shortlink/hc2977cq3c9anm98) | 10 | 参考。只借鉴表达方式，不能复制，最终以个人改造证据为准。 |
| 31 | [云服务器部署如何短链接项目？](https://www.yuque.com/magestack/shortlink/fc4ibg3h4wy41xaa) | 部署 | 选读。不是面试主线，本地完整验证后才考虑部署。 |
| 32 | [从零到一创建项目](https://www.yuque.com/magestack/shortlink/gr0chmxdtonyrx17) | 0 | 参考。了解父 POM 和模块结构即可，不要求重新建一遍目录。 |
| 33 | [删除短链接后，布隆过滤器如何删除？](https://www.yuque.com/magestack/shortlink/xwl6xbsh7ngq21bu) | 3、4 | 补读。掌握软删除、不可删除 Bloom、Set 补偿和布谷鸟过滤器方案。 |
| 34 | [消息队列为什么选用RocketMQ？](https://www.yuque.com/magestack/shortlink/wg4ka17q9b8g3q4y) | 6 | 主读。重点形成 RocketMQ、Kafka、RabbitMQ 的选型答辩。 |
| 35 | [请你介绍一下短链接项目？](https://www.yuque.com/magestack/shortlink/uni1qqmt2dukdgnx) | 1、10 | 补读。用于三分钟项目介绍，面试前再读，不在编码前背。 |
| 36 | [短链接数据库分片键是如何考虑的？](https://www.yuque.com/magestack/shortlink/uk47ps52x973q1rc) | 2 | 主读。必须掌握 `t_link` 按 gid、`t_link_goto` 按完整短链分片。 |
| 37 | [短链接项目有多少数据？如何解决海量数据存储？](https://www.yuque.com/magestack/shortlink/yskw4mocms2xez6b) | 2 | 主读。理解分表容量估算、索引、ShardingSphere-JDBC 和 Proxy 选型。 |
| 38 | [项目中短链接缓存预热是怎么做的？](https://www.yuque.com/magestack/shortlink/pp6yiowgd2buih7l) | 4 | 主读。说明创建成功后写缓存如何避免首访回源。 |
| 39 | [判断短链接是否存在为什么不使用Set结构？](https://www.yuque.com/magestack/shortlink/phmyy2gwzqbiiimm) | 4 | 主读。掌握内存占用和 Redis 大 Key 风险。 |
| 40 | [回收站管理](https://www.yuque.com/magestack/shortlink/rmv9kbockv4383sg) | 5 | 主读。配合 E5 验证移入、恢复、彻底删除和缓存变化。 |
| 41 | [如果布隆过滤器挂了，里边存的数据全丢失了，怎么恢复呢？](https://www.yuque.com/magestack/shortlink/bti8re86lpo4s80x) | 3、4 | 主读。掌握 Redis 持久化、误判和数据库唯一键兜底。 |
| 42 | [短链接管理](https://www.yuque.com/magestack/shortlink/grsrszndl2yhdyzg) | 1、3、4、5 | 参考。作为短链业务功能总览，不逐段深读。 |
| 43 | [如何通过域名访问短链接项目？](https://www.yuque.com/magestack/shortlink/ii600iaguzmzgydu) | 部署 | 选读。需要域名和公网访问时再看。 |
| 44 | [什么是SaaS短链接](https://www.yuque.com/magestack/shortlink/dw576pf7huby4n1b) | 1、10 | 主读。只吸收业务场景、系统目标和项目介绍，不把宣传语原样写进简历。 |
| 45 | [引入微服务网关组件SpringCloud-Gateway](https://www.yuque.com/magestack/shortlink/clx8v8i9muusarct) | 历史 | 选读。只用来理解原鉴权流程和为什么去除 Gateway，不作为目标架构。 |
| 46 | [如何创建聚合服务？](https://www.yuque.com/magestack/shortlink/agny0xvi1omrpd06) | 0、1 | 参考。吸收模块装入同一 Spring Boot 进程的思路，忽略 Nacos/Feign 配置。 |
| 47 | [引入网关架构后如何访问中台？](https://www.yuque.com/magestack/shortlink/sa295chmg31skate) | 历史 | 选读。仅在面试中被问“为什么去掉微服务”时作对照。 |
| 48 | [微服务架构改造](https://www.yuque.com/magestack/shortlink/od5gbxhbp3e868qm) | 历史 | 选读。本项目不采用微服务，只需能解释微服务收益与当前规模不匹配。 |
| 49 | [消息队列重复消费问题如何解决？](https://www.yuque.com/magestack/shortlink/cgvt54yl6bdlrslm) | 7 | 主读。由本文将 Redis 幂等扩展为数据库事件唯一键方案。 |
| 50 | [系统稳定性之流量控制](https://www.yuque.com/magestack/shortlink/ilc82ibx11g4g1g2) | 9 | 补读。掌握 Redis+Lua 用户限流和 Sentinel 接口限流。 |
| 51 | [短链接监控之访问设备](https://www.yuque.com/magestack/shortlink/bstgpxoaczg3tsed) | 7 | 补读。访问设备统计落库细节，面试只需理解维度聚合。 |
| 52 | [短链接编辑](https://www.yuque.com/magestack/shortlink/ynnzncmt53gd7yts) | 5 | 主读。掌握改分组、`del_time`、唯一索引和读写锁。 |
| 53 | [短链接分组模块](https://www.yuque.com/magestack/shortlink/gbgfewv2c2uvz4tm) | 1、2 | 补读。理解 `gid` 的来源和分组与分片的关系。 |
| 54 | [批量创建短链接](https://www.yuque.com/magestack/shortlink/fbkfkg4g2wdkwkot) | 1 | 选读。不是主项目亮点，知道中台返回数据、admin 导出 Excel 即可。 |
| 55 | [短链接监控之分页查询PV、UV、UIP](https://www.yuque.com/magestack/shortlink/yw3wv8qf0hntuxlm) | 7 | 补读。掌握总量字段和当日统计表如何支撑分页排序。 |
| 56 | [短链接监控之访问记录](https://www.yuque.com/magestack/shortlink/xh3zt223oy1l6s8z) | 7 | 补读。理解访问明细表和维度统计表职责。 |
| 57 | [短链接监控之访问监控](https://www.yuque.com/magestack/shortlink/eedrtifiooxscenq) | 7 | 补读。理解新老访客 SQL。 |
| 58 | [短链接监控之访问网络](https://www.yuque.com/magestack/shortlink/yx6s0ulxfa4bi65p) | 7 | 补读。理解网络维度统计，不必逐行背代码。 |
| 59 | [短链接监控](https://www.yuque.com/magestack/shortlink/rmszctb2ut5hgyiq) | 7 | 主读。作为监控体系总览，先读它再读各维度补充文章。 |
| 60 | [短链接监控之浏览器](https://www.yuque.com/magestack/shortlink/nikindycga1kl162) | 7 | 补读。浏览器维度聚合的示例。 |
| 61 | [短链接监控之地区](https://www.yuque.com/magestack/shortlink/xdryhz4cmiyfhnrd) | 7 | 补读。理解 IP 到地区的第三方依赖与失败降级。 |
| 62 | [短链接监控之UV](https://www.yuque.com/magestack/shortlink/dval9zn8nq9fcko5) | 7 | 主读。掌握 Cookie/访客标识与 UV 首次访问判断。 |
| 63 | [接口文档](https://www.yuque.com/magestack/shortlink/thzgx5edo9w9ddzl) | 0、3、4 | 补读。需要 Apifox 请求样例时查看，接口以源码为准。 |
| 64 | [用户注册](https://www.yuque.com/magestack/shortlink/sefylpeg2o7792pd) | 1、3 | 补读。可复用布隆过滤器知识；不是本轮升级主目标。 |
| 65 | [短链接不存在重定向](https://www.yuque.com/magestack/shortlink/rqvaf8l9n9oslb87) | 4 | 补读。用于 E3 和 not-found 页面说明。 |
| 66 | [短链接跳转](https://www.yuque.com/magestack/shortlink/oqhybd4hxkhmzf03) | 4 | 主读。先读其跳转原理，再进入《短链接是如何跳转长链接？》。 |
| 67 | [项目包目录介绍](https://www.yuque.com/magestack/shortlink/qgp6exxm7plz367y) | 1 | 补读。该篇正文主要是图片，直接对照当前模块目录即可。 |
| 68 | [用户登录](https://www.yuque.com/magestack/shortlink/stfykg8viwvkuf95) | 1 | 补读。理解 token 存储；最终由应用内 Servlet Filter/Interceptor 校验，不使用 Gateway。 |
| 69 | [敏感数据加密存储](https://www.yuque.com/magestack/shortlink/lokatkpe6hm1p2bt) | 9 | 补读。面试安全追问时阅读，了解 ShardingSphere 加密列。 |
| 70 | [用户分库分表](https://www.yuque.com/magestack/shortlink/hfom1h7tguh9cfgd) | 2 | 主读。理解分片键选择、分库与分表判断标准。 |
| 71 | [用户模块](https://www.yuque.com/magestack/shortlink/mgfmhmtupkl3im8w) | 1 | 选读。只在理解用户上下文、错误码和敏感字段时查看，不作为深挖主线。 |

使用规则：

1. 每个学习单元以 `03-learning-plan.md` 的“当前必读”为准，本表中其余文章按追问需要补读。
2. “选读”和“参考”不能阻塞主线。
3. 每篇读完只记录三件事：解决什么问题、对应哪段代码、能回答哪个追问。
4. 文档中的替代方案不能写成当前实现。
5. 改造完成后，涉及 Redis Stream 和旧统计行为的文档只保留历史背景，最新事实以改造后的源码、测试和 [01-upgrade-design.md](01-upgrade-design.md) 为准。
6. 本项目的最终部署架构是模块化单体，Spring Cloud Gateway、Nacos 和 OpenFeign 相关文章只用于改造前对照。

## 7. 验收标准

项目完成必须满足：

1. 不启动 Gateway、Nacos 和 Feign，只启动 aggregation 即可完成全部核心功能。
2. admin 与 project 保持模块边界，内部调用不经过 HTTP。
3. 创建、跳转和统计三条链路可以端到端运行。
4. RocketMQ 生产、消费、重试和死信可演示。
5. 重复消息不会重复增加统计。
6. 双表第二次写入失败时第一张表完整回滚。
7. 数据库事务失败时不产生缓存副作用。
8. Prometheus 可查看跳转缓存和消息链路指标。
9. JMeter 数据包含机器、部署、并发、错误率和 P95/P99。
10. 简历中的每个词都有对应代码、实验或指标。
11. 能完成至少一次 45 分钟连续追问模拟面试。
12. 能清楚区分开源项目原始功能、本人验证内容和本人改造。

## 8. 下一步

从 [03-learning-plan.md](03-learning-plan.md) 的主题 1“核心业务与请求链路”继续。

当前优先完成“创建短链”和“访问短链”两张业务链路图，只保留面试官可能追问的架构、事务、缓存和消息边界。产出 `docs/ownership/work/01-architecture.md` 并完成口头验收后，再进入主题 2“分片与跳转路由”。

