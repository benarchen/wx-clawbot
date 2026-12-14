# 协议、依赖与兼容基线

当前开发树（Codex 原生协议 + Antigravity `agy acp --stdio`）。这里集中维护双后端版本／能力／证据范围，其他页面引用本表；实际部署进度只见 [ROADMAP](../ROADMAP.md)。CLI 版本、daemon 的 initialize 版本、应用版本、SQLite schema 和路由快照不是同一对象。Codex 自 0.1.17 起采用 SemVer 向前自适应准入（严格模式见下文），低于基线或超出上限的版本拒绝。

## 当前能力矩阵

“代码准入”表示实现允许对应版本；“schema”表示匹配二进制生成并核对的字段；“真实原生”表示实际连接／任务／交互等指定范围；“手机”只表示本人实际收发或显示。任何一栏都不能自动推出其他栏通过。

| 实际 app-server 版本 | 核心代码／schema 准入 | 真实原生证据范围 | 图片代码／schema 与手机证据 | 结构化异步问题 |
| --- | --- | --- | --- | --- |
| 0.163.0 | 允许，[fixture](../tests/fixtures/codex-contract.json) | 初始 CLI 为此版本，初始 daemon 为 0.164.0；不借 CLI 版本宣称相同 daemon 全动态验收 | 不开放 | 不开放 |
| 0.164.0 | 允许，W01 匹配 schema | [W02](validation/w02.md)、[W03](validation/w03.md)：既有对象、多轮、同步交互及专用队列，TUI 反例保留 | 不开放 | 不开放 |
| 0.165.0 | 允许，[33 份契约比较](validation/codex-0165.json) | IMG01／HOST01 相关原生任务与恢复 | 开放；[IMG01](validation/image-input.md)有单图手机闭环；同消息图文未验收 | 不开放 |
| 0.166.0 | 允许，[36 份比较](validation/codex-0166.json) | [HOST01](validation/host-lifecycle-recovery.md)、[ASK01](validation/async-questions.md)、[ENG01](validation/engineering-hardening.md)各自范围 | 开放；HOST01 2026-10-30 07:43／07:46 有原图唯一 turn 及本人收件，MD01 有单图真实任务 | 允许；原生反例、补充模式与手机证据见 ASK01，不承诺首答独占 |
| 0.167.0 | 允许，[38 份比较](validation/codex-0167.json) | [真实冷启动](validation/iterm-cold-start-live.md)、[TGT01](validation/wechat-independent-target.md)、[TGT02](validation/native-session-no-footer.md)：各自身份、选择、创建、恢复范围；[0.1.6 发布](validation/codex-0167-release.md)后核心已交付 | 代码／schema 开放；新版图片手机整链路仍未验收，不借旧版通过填补 | 结构化入口不开放，专项动态验证未完成；核心同步协议准入不等于该能力开放 |
| 0.169.0 | 0.1.12 代码准入，[43 份契约比较](validation/codex-0169.json)，准确 managed 生成 479 份；真实只读握手／目录／额度已过 | 专用 Controller 5 次设置／3 任务及清理、本人微信统一设置／Fast／额度／桌面采用／busy 拒绝／清理及最终展示实收通过；源码纳入 0.1.12，实际运行见 ROADMAP | 本版关闭；不据结构相近开放 | 0.1.15 开放，[异步专项](validation/async-questions-0169.md)完成精确协议比较、原生双题补充、本人微信自由文字闭环及清理；正式包仅版本元数据不同，[发布／加载](validation/async-questions-release.md)已核验，不扩写为选择项手机通过 |
| 0.177.4 | 默认允许，严格模式拒绝连接 | 隔离可见会话单张 PNG 识图、唯一入队与结果回读通过 | 0.2.6 开放，见[单图核验](validation/codex-01774-image.md)；手机实收未验 | 沿用向前兼容策略 |

表格表示实际覆盖，没有声称每个已允许版本都重跑全部动态关卡。0.167.0 新增的可选 requiredHumanApproval／humanCommand 未声明支持；音频等新增 schema 字段也不构成本项目能力。图片仍要求当前模型支持，不自动换模型或去图重试。

维护源为 [CodexConnection](../src/wx_clawbot/agents/codex.py) 的 `SUPPORTED_SERVER_VERSIONS`／`image_input`、[NativeControls](../src/wx_clawbot/native_controls.py) 与 [AsyncQuestions](../src/wx_clawbot/async_questions.py) 的独立门禁。版本适配自 0.1.17 起采用 SemVer 向前自适应策略：以已验证版本为基线，对 `[0.169.0, 0.300.0)` 范围内的版本（如 `0.170.0+`）自动放行核心连接、NCM01 原生控制与结构化异步追问。设置 `WX_CLAWBOT_STRICT_NATIVE_VERSIONS=1` 时，各能力退回各自静态白名单。

Codex 图片单独判断。保留 `0.165.0`、`0.166.0`、`0.167.0`，0.2.6 另对通过核心握手的 `[0.177.4, 0.300.0)` 三段式正式版本开放。预发布、非规范版本和 `0.169.0` 至 `0.177.3` 未纳入图片扩展。协议结构不能推导服务端幂等、两端竞争、显示或手机送达。同步／异步区别见[交互契约](async-questions.md)。

## NCM01：原生命令独立门禁

静态白名单为 `0.167.0`／`0.169.0`，自 0.1.17 起向前自适应放行 `[0.169.0, 0.300.0)`（设 `WX_CLAWBOT_STRICT_NATIVE_VERSIONS=1` 回退白名单）；`0.163.0` 至 `0.166.0` 不开放。loaded-only 设置快照、联合 model／effort、Fast、事件加回读、准确任务采用和已知 busy／queued 拒绝分别已有离线及真实证据。0.169.0 的专用原生与本人手机功能验收、桌面后续采用、原设置／B／配置保护及自有终端清理通过；源码纳入 0.1.12，Git 交付与实际运行见 ROADMAP。即时 TUI 旧显示限制保留，不强制刷新；桌面竞争不承诺原子保护，Fast 不证明实际请求档位、提速或计费。

账号额度从同运行时 account/rateLimits/read 取得主次窗口和多桶，只请求 excludeResetCreditDetails=true，不传 Reserve 能力、不切账号或刷新认证；两版只读与本人手机额度实收均有证据。默认 status 按本人要求隐藏内部 token 统计，保留账号范围、未知值与北京时间查询时点；展示优化的同包检查、窄屏渲染及本人微信实收均已完成，分层证据见[专题](native-controls.md)及[0.169.0 记录](validation/codex-0169.md)。

0.169.0 设置读取的生命周期另有[真实验证](validation/native-settings-lifecycle.md)：订阅保持时关闭 TUI 仍 loaded；跨连接归档会卸载，但检查与 resume 之间发生归档时原生明确拒绝恢复。结论仅限已测路径，不扩写成所有版本或所有卸载方式的原子保护。

0.1.14 会话通知的 0.169.0 专用验证见[通知记录](validation/session-notifications.md)：同代次连接恢复、实际 30 秒期限、关闭 TUI 的有效选择、输入卸载／观察保留、历史静默和观察单独失效分别核对；不扩大协议准入，未另行重启共享 daemon 验证换代，手机证据单列。

## 版本与重建

采用 daemon 实际报告的匹配原生可执行文件生成 `app-server generate-json-schema --experimental`，核对全部桥接所用方法和嵌入类型；稳定版另核，原生队列仍是实验接口。生成文件原始摘要与最小字段保存在 fixture／逐版本 JSON，不能把当前网络文档替代版本匹配证据。

重建环境使用 Python 3.14 和 [requirements.lock](../requirements.lock) 的精确哈希；构建后端固定 `setuptools==80.9.0`。开发安装见[开发指南](development.md)，冻结 wheel／manifest 和非 editable 安装见[运维](operations.md#eng01独立运行制品与开发隔离)。升级原生后先看实际版本和安全握手／schema，不自动安装、重启 daemon 或修改用户配置。

## 维护与许可证

下表是当前锁定职责，不是重新完成依赖安全审计；完整直接／传递版本和发行哈希以 lock 为源，许可见[第三方声明](../THIRD_PARTY_NOTICES.md)。

| 依赖 | 必要职责与标准库不足 | 已有审查来源 |
| --- | --- | --- |
| iterm2 2.30；protobuf／websockets 为传递链 | 官方宿主管理协议，标准库不能替代 SDK | W01 历史发布／维护抽样及许可证记录 |
| websockets 17.3 | 原生 Unix WebSocket，亦与 SDK 传递链共用 | W01 固定基线，离线连接契约 |
| segno 1.6.6 | QR 编码，避免自行实现或引入网络生成器 | [微信协议](wechat-protocol.md)中的固定来源与扫码证据 |
| cryptography 50.0.2；cffi／pycparser | 图片 AES 解密，不自写密码算法 | [IMG01](validation/image-input.md)发行、许可和维护抽样 |
| Pillow 13.0.0 | 完整 JPEG／PNG 解码及资源校验，不能只看扩展名 | IMG01；不调用字体功能，不声称完整字体链安全审计 |
| markdown-it-py 4.2.0；mdurl | 确认 Markdown 节点结构、保护代码／链接并分段 | [MD01](validation/wechat-markdown.md)中的选型与格式测试 |

W01 的历史 SDK／依赖样本检查只代表当时证据；新增核心依赖或变更分发形态须重新核对维护、版本和许可，不照搬旧“最新版本”。本项目 MIT 不重授权依赖，iterm2 SDK 的 GPLv2+ 组合分发边界保持。

## 连接与接口边界

native-probe 只读检查 socket 归属／模式／设备 inode、initialize 实际版本与握手；不创建、resume 或执行会话。doctor 的 verified_schema 不能证明任意 TUI 属于这个 daemon。SDK 连接授权也不能证明准确 thread 已可输入。

iTerm2 未运行时后台不反复拉起；显式合法会话命令可按需连接，可见创建须授权及准确握手。既有原生会话可在宿主缺席时复验后继续。身份及预算见[身份契约](native-session-identity.md)，宿主恢复见[运维](operations.md#iterm2-退出按需启动与恢复)。

## 微信参考冻结

腾讯公开参考固定 commit `874637a0dbc24050f72d1385add4fc6170a2d726`，package.json 2.4.10、MIT。W01 六份、W04 消息类型及 IMG01 媒体／AES／CDN 四份，共十一份固定链接与 SHA-256 见[清单](wechat-reference.json)。未 vendor 全部平台，也未访问本机其他桥接项目。逐字段请求与客户端身份见[微信协议](wechat-protocol.md)。

## ASK01：结构化异步补充

准确订阅的 item/completed agentMessage 具有 delivery=async、questions、准确 item／thread／turn 才登记；phase=final_answer 不能替代 turn 终态。通过带 expectedTurnId 和稳定 client 的 turn/steer 进入原活动轮次，原生可能同时接收两端答案。单次提交、冲突与模型采用边界见[异步契约](async-questions.md)。当前门禁只见本页矩阵，不从普通问句猜入口。

## 0.167.0 兼容核验

2026-11-07 匹配 binary 生成 470 份实验 schema，核对 38 份相关契约，与摘要匹配的 0.166.0 样本比较；原始摘要和变化路径见对应 JSON。核心修正经 712 项及真实冷启动后随 0.1.6 交付，后续 TGT02 随 0.1.8 去除 ID 显示依赖。旧“候选未部署”仅是历史时点，专项图片／异步边界仍以矩阵为准。

## 历史采样索引

| 日期／阶段 | 当时范围与局限 |
| --- | --- |
| 2026-10-24 W01 | Python 3.14.5、iTerm2 3.7.6，CLI 0.163.0／daemon 0.164.0；首次 SDK 探测失败后 W02 继续真实验证 |
| 2026-10-28 兼容 0.165.0 | 新可选列表字段及错误类型与原必需字段兼容；只读握手不代表全动态重验 |
| 2026-10-30 兼容 0.166.0 | 467 份生成、36 份核对；图片 schema 先通过，后由 HOST01 补真实图片与本人收件 |
| 2026-11-07 兼容 0.167.0 | 470 份生成、38 份核对；核心／图片 schema／异步专项区分如上 |

原维护抽样链接、完整叙述和当时测试数量保存在[整理前基线](https://github.com/benarchen/wx-clawbot/blob/8278de5645a57f2fc0348b746d59899bfe0bdadd/docs/protocol-baseline.md)及各阶段证据；本次文档整理没有重新连接或执行原生任务。

## 0.169.0 衔接核验

会话列表指定 currentAccountOnly=true／includeAttachedThreads=false，准确读取拒绝 attached 对象；模型目录的 modelProvider 使用已选原生 provider，未指定的目录查询保持运行时默认。新增结果 moderation／display 指令保守提示由原生客户端处理，不能直接透传正文；可选 environments／responsesapiClientMetadata 不发送，不管理新环境或元数据。0.1.12 当次交付关闭图片和异步，历史范围、失败记录及动态操作卡见 [0.169.0 记录](validation/codex-0169.md)。2026-11-16 开发树仅扩展异步，问题卡也复用展示限制检查；图片门禁保持，候选证据和未验层级见本页矩阵及[专项记录](validation/async-questions-0169.md)。

## AGY01：Antigravity（`agy acp`）协议基线

0.2.0 正式交付 Antigravity 后端、0.2.1 升级为零常驻待机与按需空闲回收，采用官方 `agy acp --stdio`（Agent Client Protocol，JSON-RPC 2.0 over stdio，零新增第三方依赖），隔离实测基线为 `Antigravity ACP Server 1.5.14`（0.2.0）与 `1.5.20`（0.2.1，`protocolVersion: 1`），最小脱敏契约样本见 [antigravity-acp-contract.json](../tests/fixtures/antigravity-acp-contract.json)。

| 能力项 | 实测状态（`agy 1.5.14 / 1.5.20`） | 实现约束与边界 |
| --- | --- | --- |
| 握手与会话新建／恢复 | `initialize`、`session/new`、`session/resume`、`session/close` 实测通过；`agy --conversation <id>` 互通；2026-11-30 `agy 1.5.20` 隔离实测跨子进程重启 `session/resume` 上下文无损（唤醒耗时约 2.5--3.2 秒） | 0.2.1 起默认零常驻待机（`standby`）、按需单飞拉起、空闲 5 分钟回收、40 分钟安全间隙轮换；不拉起 iTerm2；不修改全局 `~/.gemini/antigravity-cli/settings.json` |
| 会话发现 | 仅列出当前桥接逻辑活跃的 Antigravity 会话；重启以待机态逻辑恢复上次聚焦目标（不预拉子进程）；未选中且空闲超 24 小时自动释放逻辑会话（不删磁盘历史） | 过滤 `.tmp` 临时子目录与越界目录；`/sessions` 纯查询不唤醒子进程；`/cd`、`/new`、`/focus` 与 `/agy status` 附带 `agy --conversation <id>` 电脑接手命令 |
| 文本与单图执行 | `session/prompt` 文本与单张 PNG／JPEG base64 `image` 块实测通过 | `session/update` 在 stdout 字节流内同步按序归集，消除流式块与响应竞态；并发 `session/prompt` 由桥接强制单会话串行 FIFO 排队；按需唤醒或 `session/resume` 失败时干净标 `failed` 而非误锁 `unknown` |
| 中断 | `session/cancel` 返回 `stopReason: "cancelled"` 实测通过 | `/stop` 撤销 `received` 或发送 `session/cancel` 等待确认 |
| 模型与思考强度 | `session/set_config_option`（`model`/`thought_level`）与 `session/set_model` 实测通过；`agy 1.5.20` 实测跨子进程重启后临时会话模型配置重置为当前登录账号默认 | 仅影响当前会话，忙碌时拒绝；不支持 Codex 专属 `/fast`；子进程回收或切换账号后建议按需用 `/model` 复核 |
| 权限审批与追问 | `session/request_permission` 遵循 ACP v1；`ask_question` 以 `end_turn` 文本结束当轮 | 严禁传 `--dangerously-skip-permissions`；仅映射一次性 `allow_once`／`reject_once`／`cancelled`；受用户本机 Antigravity 权限配置影响 |
| 桌面实时观察 | 无本地共享多客户端 daemon | `/attach` 对 Antigravity 会话明确拒绝 |
