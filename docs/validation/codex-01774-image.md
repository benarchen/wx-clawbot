# IMG01 · Codex 0.177.4 单图输入核验

2026-12-14，开发树。正式制品 0.2.5 在图片下载及任务创建前检查 `image_input`，旧白名单未包含 0.177.4。新增握手用例在修复前复现了该拒绝。修复只调整 Codex 连接的图片能力标志，保留[版本边界与严格模式](../protocol-baseline.md#当前能力矩阵)，不切换模型，不重放已拒绝或结果未知的输入。

## 版本与协议

用 `codex app-server daemon version` 对照实际 app-server 和匹配的 managed 可执行文件，均为 0.177.4。用该文件执行 `app-server generate-json-schema --experimental` 生成 495 份 JSON，聚焦核对以下 8 份 v2 契约。括号内为文件 SHA-256 前 12 位。

| 契约 | 核对结果 |
| --- | --- |
| ThreadQueueAddParams（`240db55be5b3`） | 必填 `threadId`、`clientUserMessageId`、`input`。文本与 `localImage` 可同列，后者只需 `type` 和字符串 `path`，`detail` 可省略。 |
| ThreadQueueAddResponse（`692d4b31515d`）、ThreadQueueListResponse（`d99b8f148e55`）、ThreadQueueListParams（`b4c889089eee`） | 新增回执 `queuedSubmission` 和列表 `data` 中的队列项包含 `id`、`clientUserMessageId` 和 `input`。列表支持按线程分页。 |
| ThreadReadResponse（`14937dba294e`）、ThreadTurnsListResponse（`c8ef4f58f691`）、ItemStartedNotification（`f4c074eeef39`）、TurnCompletedNotification（`4fb11a6567be`） | 用户消息包含 `content`，可携带 `clientId`，支持本地图片。助手消息含 `text`。字段存在不保证运行时一定提供可选关联标识。 |

## 离线行为

[连接与队列回归](../../tests/test_codex_connection.py)使用 Unix WebSocket 合成对端。连接 30 项、图片相关 55 项、原生队列 12 项共 97 项通过，无失败或跳过。覆盖版本上下界、异常后缀、严格模式、图文载荷、附件校验、取消、模型拒绝不降级及未知提交不重放。

另用隔离 SQLite 账本和合成入站消息经过 Controller、Execution、图片准备与 NativeQueue。模拟下载和原生对端，0.177.4 空闲 PNG、忙碌 JPEG 均核对文件字节、唯一入队、目标线程、客户端标识和模拟完成回执。0.177.3 未下载、未建任务、未入队。

## 隔离原生验收

2026-12-14，本人授权在本机 Codex `0.177.4` 上执行单图验收。使用开发树、隔离 SQLite 账本、临时项目及一个专用 iTerm2 窗口和标签。通过 `/cd` 完成可见会话握手，核对实际运行时、线程、原生会话和启动进程。微信入站与下载使用合成数据，未连接微信发送端。

- 输入为一张 960 × 540 静态 PNG，含随机 6 位数字及三个彩色图形。消息不附文字，桥接自动补入默认提示。数字未写入提示，验收要求模型直接识图并按从左至右的顺序回答。
- 实际经过 Controller、图片校验与私有附件落盘、NativeQueue 和原生模型。只调用一次 `thread/queue/add`，入队图片、原生历史图片与测试样本逐字节一致，附件 SHA-256 复核通过。
- 除启动核验外只有一个业务轮次。队列回执、客户端标识、原生轮次和账本任务对应，任务为 `completed`。识图轮次无工具调用，随机数字与三个图形的颜色、形状和顺序均正确。隔离 Outbox 仅生成一条最终结果，内容核对通过，状态为 `pending`，投递尝试为 0。
- 清理前复核原线程空闲、队列为空、窗口及进程归属一致。清理后确认专用窗口、标签和进程均已退出。Codex 与桥接配置文件、托管 plist 的文件标识、尺寸和修改时间未变。

## 验收边界

本轮真实原生覆盖空闲会话单张 PNG。忙碌时的 JPEG 仅有离线证据。未验证真实微信收图、CDN 下载、手机实收或正式制品切换。向前兼容范围表示代码准入，不代表逐版动态验收。
