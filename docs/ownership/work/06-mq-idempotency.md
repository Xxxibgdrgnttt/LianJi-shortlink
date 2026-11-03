# 主题 6：消息可靠性与幂等验收记录

## 当前实现

- 点击事件通过 RocketMQ 异步发送，消息 Key 使用 `eventId`。
- 消费异常抛出后由 RocketMQ 重试，当前最大重试次数为 3。
- Redis 使用 `short-link:idempotent:{eventId}` 做快速去重，状态有效期为 2 分钟。
- 新增 `t_link_stats_event`，以 `event_id` 主键作为数据库最终幂等依据。
- 统计消费者在同一个本地事务中先插入事件账本，再更新 `t_link`、访问明细和维度统计。
- 重复 `event_id` 发生唯一键冲突时直接返回，不重复累加统计。

## 幂等流程

```text
RocketMQ 消息
  -> 校验 eventId
  -> Redis 快速去重
  -> 获取完整短链维度的读锁
  -> 插入 t_link_stats_event
       -> 唯一键冲突：跳过副作用并确认消息
       -> 插入成功：继续
  -> 查询最新 gid
  -> 更新 t_link 总量与访问统计
  -> 提交事务
  -> 释放读锁
  -> 标记 Redis 处理完成
  -> 返回并确认 RocketMQ 消息
```

事件账本和统计更新在同一事务中，任一步失败都会回滚事件记录，消息重试后可以重新处理。事务提交但 Redis 状态写入失败时，重投会在数据库唯一键处停止，不会重复增加统计。

## 已完成验证

测试短链：

```text
nurl.ink:8003/1RSfTI
```

核心测试步骤：

1. 记录基线：总 PV 为 1，访问明细为 1 条，事件账本为 0 条。
2. 发送 `eventId=idem-0efce617407d400a985e43e92ed40b47` 的统计消息。
3. 首次消费后：总 PV 为 2，访问明细为 2 条，事件账本为 1 条。
4. 删除 Redis Key `short-link:idempotent:idem-0efce617407d400a985e43e92ed40b47`。
5. 使用同一 `eventId` 再发送一次消息，RocketMQ 返回 `SEND_OK`。
6. 第二次消费命中 `t_link_stats_event` 主键冲突。

最终结果：

```text
总 PV：2
访问明细：2 条
事件账本：1 条
```

第二次消费日志显示：

```text
跳过已处理的短链接统计事件
processed=false
```

这证明 Redis 快速去重状态被删除后，数据库事件唯一键仍能阻止重复累加。

## 尚未验证

- 暂停消费者后的积压与恢复追平。
- Broker 停止时跳转仍返回 302、统计发送失败的完整业务验证。
- 事务提交后、ACK 前进程异常的故障注入。
- 死信队列消费、告警和人工重放。

## 构建验证

```text
mvn -B -Dmaven.repo.local=.m2repo -DskipTests -pl aggregation -am clean package
```

构建结果：成功。
