# 阶段 0：模块化单体运行基线

## 目标

只启动 `aggregation`，不使用 Gateway、Nacos、OpenFeign 或 LoadBalancer，完成登录、创建短链接、302 跳转和访问统计。

## 环境

- JDK 17：`C:\Users\刘晨·添\.jdks\ms-17.0.18`
- MySQL：`127.0.0.1:3306`，数据库 `link`
- Redis：`127.0.0.1:6379`，本地实例未设置密码
- RocketMQ 5.3.2：NameServer `127.0.0.1:9876`，Broker `127.0.0.1:10911`
- Maven 依赖缓存：`.m2repo`

MySQL 密码不写入仓库。启动应用前通过 `MYSQL_PASSWORD` 环境变量注入：

```powershell
.\scripts\start-aggregation.ps1
```

脚本会隐藏输入密码、启动 Jar，并把日志和 PID 写入 `aggregation\target`。

## 数据库初始化

数据库结构和测试数据来自：

```text
resources/database/link.sql
resources/database/link-data.sql
```

测试账号：

```text
admin / admin123456
```

## 构建

```powershell
$env:JAVA_HOME = 'C:\Users\刘晨·添\.jdks\ms-17.0.18'
$env:Path = "$env:JAVA_HOME\bin;$env:Path"
mvn.cmd -B '-Dmaven.repo.local=.m2repo' '-DskipTests' -pl aggregation -am clean package
```

构建产物：

```text
aggregation\target\shortlink-aggregation.jar
```

## 前端

```powershell
cd console-vue
npm ci --ignore-scripts
npm run build
```

开发代理指向：

```text
http://127.0.0.1:8003
```

## RocketMQ

RocketMQ 二进制包位于 `.cache/rocketmq/rocketmq-all-5.3.2-bin-release`，该目录已被 Git 忽略。启动命令：

```powershell
.\scripts\start-rocketmq.ps1
```

脚本会：

- 检测并启动 NameServer 和 Broker，避免重复启动。
- 将运行数据放在 ASCII 路径 `C:\tmp\shortlink-rocketmq`，规避 Windows 中文路径解析问题。
- 自动创建 `short-link-stats` Topic 和 `short-link-stats-consumer` 消费组。

统计消息默认配置：

```text
类型：RocketMQ
Topic：short-link-stats
Tag：access
Producer Group：short-link-stats-producer
Consumer Group：short-link-stats-consumer
最大重试次数：3
```

当前已完成：

- RocketMQ Spring Starter 2.3.6 与 Spring Boot 3.0.7 依赖验证。
- Spring 客户端发送、Tag 过滤、监听消费和消息 Key 冒烟验证。
- `mqadmin clusterList` 可发现本地 Broker。

尚未完成：

- 应用完整业务链路 E2E，当前缺少 `MYSQL_PASSWORD`。
- 业务消费失败重试、死信和重复投递验证。
- 数据库事件唯一键幂等。

## 验证记录

### E1：登录

登录接口：

```text
POST /api/short-link/admin/v1/user/login
```

使用测试账号登录成功，返回 Redis Token。

### E2：创建短链接

请求：

```text
POST /api/short-link/admin/v1/create
```

验证结果：

```text
gid=tSUBMP
短链接=http://nurl.ink:8003/1RSfTI
```

### E3：访问短链接

请求：

```text
GET /1RSfTI
Host: nurl.ink:8003
```

实际响应：

```text
HTTP/1.1 302
Location: http://127.0.0.1:8003/page/notfound
```

### E4：统计消费

访问一次后，统计接口返回：

```text
pv=1
uv=1
uip=1
daily.pv=1
```

数据库同时验证：

```text
t_link total_pv=1, total_uv=1, total_uip=1
t_link_stats_today today_pv=1, today_uv=1, today_uip=1
t_link_access_logs access_log_count=1
```

## 已验证配置

- 父 POM 只包含 `admin`、`project`、`aggregation`
- `admin` 通过本地 Service 调用 `project`
- Token 校验迁移到应用内 `TokenValidateFilter`
- Sentinel 使用独立 `sentinel-core` 和注解切面
- 最终可执行 Jar 不包含 Spring Cloud、Nacos、Feign 或 LoadBalancer
- MySQL、Redis 和 ShardingSphere 初始化成功

## 已知问题与说明

- Maven 当前使用旧版 compiler plugin，源码已固定 UTF-8；后续可升级编译插件。
- 统计日期查询已改为包含结束日完整一天。
- 高德地区接口失败时降级为未知地区，不阻断其余统计落库。
- 当前统计消息默认使用 RocketMQ；Redis Stream 保留为 `short-link.stats.mq.type=redis-stream` 配置对照。
