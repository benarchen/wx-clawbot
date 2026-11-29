# 当前进度

唯一项目进度源。设计文档与施工清单描述范围及要求，不作为完成声明。

## 当前阶段

Antigravity（`agy acp --stdio`）零常驻待机与按需空闲回收已随 **`0.2.1`** 正式交付并本机加载：新增 `agents/antigravity_manager.py`，实现启动零进程 `standby`、并发单飞按需拉起、5 分钟空闲自动回收（`WX_CLAWBOT_AGY_IDLE_TTL` 可调）、40 分钟软上限安全间隙自动轮换（`WX_CLAWBOT_AGY_MAX_LIFETIME` 可调）与 `/agy restart` 显式回收，根治后台旧 `agy` 子进程 55 分钟 OAuth 续期覆写 macOS Keychain 账号的问题；活跃 turn、排队任务与待处理审批绝不误杀，按需唤醒或 `session/resume` 失败干净标 `failed` 不误锁 `unknown`。离线 1072 项全量门禁、本机 `agy 1.5.20` 隔离 7 步真机自测、冻结包 `0.2.1-45f3d49219f6`、功能提交 `437e6dc`、`main` 快进、固定 annotated `v0.2.1` 与双分支／标签原子推送全部通过；本机 `local.wx-clawbot` 在 13 表一致性备份后 1.321 秒恢复运行（PID `86618`、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程），12 项注册项目与旧数据完整保持（SQLite schema 6 / 路由快照 version 2）。[验证与发布归档](docs/validation/v021-agy-lifecycle-release.md)。

V020 多 Agent 架构全面加固与 Antigravity（`agy acp`）完整兼容已随 **`0.2.0`** 正式交付并本机加载：8 项架构与项目负责人审查问题 100% 闭环（`admission-release` 支持 Antigravity `unknown` 占用审计解锁、`agy` `/model set` 接入 `ControlJournal`、`watch_agy()` 断连清 `catalog.sessions`、支持纯 `agy` 无 Codex 独立启动、死代码清理与 `antigravity_codec`/`registry` 策略收口、全量跨文档与 F01–F03 架构 SVG 重渲染视觉核验）。正式冻结包 1064 项／57.50 秒及全部必需检查、本机 `agy 1.5.14` 隔离 9 步自测与本人微信复测通过；功能提交 `d87587e`、`main` 快进、固定 annotated `v0.2.0`、双分支／标签原子推送及独立远端核验通过；本机同一正式独立制品 `0.2.0-d7356c74be88` 在 13 表一致性备份后 1.307 秒恢复 `native`/`antigravity` ready（PID `79593`），12 项注册项目与旧数据完整保持（SQLite schema 6 / 路由快照 version 2）。[施工清单](goals/20261123-2225-v020-multi-agent-hardening-and-release.md)、[发布与运行](docs/validation/v020-multi-agent-release.md)。

Codex 原生版本基线向前自适应已随 0.1.17 正式交付并本机加载：支持 SemVer 向前自适应门禁（兼容放行 0.170.0+ 等静默升级版本并自适应高级特性，支持 WX_CLAWBOT_STRICT_NATIVE_VERSIONS 严格模式）。正式冻结包 1041 项／52.829 秒及必需检查全部通过；新增针对性单测覆盖版本自适应与严格模式。功能提交、main 快进、固定 annotated v0.1.17、双分支／标签原子推送及独立远端核验通过。本机同一正式 wheel 恢复 host／native ready，旧数据、当前设置与其他原生进程保护通过。[发布与运行](docs/validation/codex-forward-compatibility-release.md)。

静态审计缺陷修复与工程治理已随 0.1.16 正式交付并本机加载：加固临时文件 0o600 权限防线、消除 maintain 图片异常穿透、retire 超时排空与 inflight 计数器化、剥离控制命令分发并统一事务上下文管理器。正式冻结包 1036 项／52.994 秒及必需检查全部通过；新增针对性测试覆盖盲区。功能提交 f5926af、main 快进、固定 annotated v0.1.16、双分支／标签原子推送及独立远端核验通过。本机同一正式 wheel 恢复 ready，PID 67074，旧数据、当前设置与其他原生进程保护通过。[清单](goals/20261118-1823-audit-remediation.md)、[发布与运行](docs/validation/audit-remediation-release.md)。

异步追问修复已随 0.1.15 正式发布并本机加载：分类通知与项目／任务关联、async 追问结果分离、0.169.0 补充及展示限制检查完成。正式冻结包 1028 项／51.716 秒及必需检查、专用原生双题与本人微信自由文字两图和准确清理通过；正式包仅版本元数据与已验候选不同。功能提交 94b4152、main 快进、固定 annotated v0.1.15、双分支／标签原子推送及独立远端核验通过。本机同一正式 wheel 22.166 秒恢复 ready，旧数据、当前设置与其他原生进程保护通过；测试前项目／目录恢复，输入／观察保持为空。[功能记录](docs/validation/async-questions-0169.md)、[发布与运行](docs/validation/async-questions-release.md)。

会话状态与异常通知已随 0.1.14 正式交付并本机运行：具体原因与输入／观察角色分离，历史记录失效静默，30 秒连接通知、持久去重和准确恢复通过必要验收。冻结制品 977 项／50.256 秒、0.169.0 专用原生及本人微信两条通知截图通过；四个自有终端已关闭，原未聚焦上下文和旧数据保持。功能提交 8b84d30、main 快进、annotated v0.1.14 及双分支／tag 原子推送独立核验通过；本机沿用同一已验独立制品，实际来源、唯一消费者及 host／native ready 再核通过。[通知与发布记录](docs/validation/session-notifications.md)。

可见启动 manifest 继承修复已随 0.1.13 正式交付并本机加载：iTerm2 残留旧 release 环境时仍成功创建一个自有窗口、完成唯一原生握手并准确清理；启动命令显式固定当前 manifest／清除开发残留。功能提交 de4c8dd，main 快进、annotated v0.1.13 和双分支／标签原子推送并独立核验；本机切换 21.361 秒恢复 host／native ready，旧数据及原选择保持。[修复与发布记录](docs/validation/visible-launch-manifest.md)。

残留修正及后续原生验证通过：4 处已确认残留已修正；0.169.0 保持订阅关闭 TUI、跨连接归档和 loaded／resume 间归档均真实验证，原生拒绝恢复已归档对象，独立核验无重新加载。完整 934 项／47.460 秒及必需检查通过；分类清理释放 1999.9 MiB，原始证据／原件保留。本轮修正与验证已提交、main 快进、双分支原子推送并独立核验；本人后续授权的维护制品已加载，元数据仍为 0.1.12，实际 source 4790db2／wheel a73b28b3，8.318 秒 host／native ready，旧数据及原选择保持，既有标签不移动。[维护部署](docs/validation/maintenance-deployment.md)。[验证及收尾](docs/validation/native-settings-lifecycle.md)。

NCM01 已按确认范围验收交付，原生 Goal 已实际 complete：统一模型／推理、Fast、status、help，以及输出精简／分组／同名去重均已完成。0.169.0 专用原生、本人微信功能及最后四图展示实收通过；最终 source b380026／wheel 54e9ad5c 同包 932 项／47.553 秒及必需检查、36 T／16 A／8 D 与跨文档核对通过。一次性程序在准确终态／空闲后正常备份切换，6.972 秒 ready；实际来源、旧账本／控制记录／配置／12 注册项及所选目标独立复核通过，程序已退出。测试设置及自有双标签已收尾，原兼容候选的临时阶段结束；0.1.12 已提交、main 快进合并、annotated v0.1.12 及双分支／标签原子推送并独立核验；冻结包 932 项／47.572 秒与必需检查通过；本人后续已授权切换同一 0.1.12 正式独立制品，16.641 秒 ready、实际来源及旧数据保护通过。[Git 记录](docs/validation/native-controls-release.md)。[最终记录](docs/validation/codex-0169.md)。

MVP 已按确认范围交付。最近正式发布及日常运行均为独立非 editable 0.2.1／schema 6，路由快照 version 2；dev／main 及 annotated v0.2.1 已公开同步。[正式发布与运行证据](docs/validation/v021-agy-lifecycle-release.md)。这是一份进度快照，不代表每次读文档均实时探测服务。

微信独立选择且首次接入无需状态栏／标题 ID：后台按注册根及已知准确 cwd 发现，准确原生身份／loaded／订阅复验；可见新建保留自有 boot 与唯一完成握手。桌面切换不改投，关闭窗口后以原生可用性为准，unknown 不重放。[当前身份契约](docs/native-session-identity.md)、[TGT02 验收](docs/validation/native-session-no-footer.md)。

DOC01 文档整理已验收交付：标准 PRD、五类实际渲染／视觉检查的架构图、现行技术与 ADR、开发／测试／安全／运维、导航及需求追溯齐备。16 个共同事实、22 项冲突／范围问题已复核关闭，113 个原文件逐项有处置。原生 Goal 已实际 complete，成果已随 0.1.9 公开交付。[施工清单](goals/20261108-0130-project-documentation-restructure.md)、[报告](docs/validation/documentation-restructure.md)。

`/sessions` 纯查询与 `/help` 核对已随 0.1.9 发布并本机加载：保留输入目标／观察／任务，不启动宿主或触发对账；退出输入目标使用 `/unfocus`。帮助覆盖 15 个命令及 6 个别名，开发阶段 765 项及最终版本 771 项检查通过。[修复与核对记录](docs/validation/sessions-query-help.md)。

冷启动零额外 Shell 修复已随 0.1.9 发布并本机加载：AppKit noop 首事件与退出即失效的启动参数，不写持久偏好；一次应用启动、一个窗口、双项目两个 Codex 标签、重复 cd 复用与自有终端清理通过，冻结制品 771 项通过。首轮失败保留，发布部署没有重复操作用户终端。[验收记录](docs/validation/iterm-single-window.md)。

`/help` 已随 0.1.10 发布并在本机加载，进一步精简为短说明：15 条命令及 6 个别名保持，每条说明最长 17 字，正文 578 字符；参数记号、列表期限和 ID 提示保留，详细边界仍见[命令契约](docs/command-contract-proposal.md)。文档收尾规范与相关版本／历史时点修正一并交付；结果见[发布记录](docs/validation/help-release.md)。

## 交付状态与运行说明

- W00 至 W08、IMG01 单图、HOST01、MD01 Android 必要范围、PERF01，以及 REC01、ASK01、ENG01、AUD01、冷启动与 TGT01／TGT02 已按各自确认范围交付；不扩写为所有客户端、原生版本和交互全部通过。
- 2026-11-09 正式部署 0.1.11 的冻结制品、实际 argv／cwd／manifest、父子来源、唯一消费者及旧数据保护见[发布记录](docs/validation/project-management-release.md)，835 项检查通过。双端项目管理与旧 /projects 兼容已加载；发布时原注册配置和 659 旧回执／两条 unknown 保持；后续已按本人明确指定完成本机项目总目录一层初始化，保留 2 项、新增 10 项，共 12 项。原生 ready，iTerm2 保持退出；0.1.10 及更旧记录仅属于各自历史阶段。
- 长期分版本发布与本机证据见[本机交付索引](docs/validation/local-release.md)和各带日期记录；旧候选／已部署历史不再堆入当前阶段。初始工作包验收入口如下，后置范围仍见待办。
- 自有 MIT 及第三方原许可已公开同步；组合发行边界见[第三方声明](THIRD_PARTY_NOTICES.md)。历史 unknown 保留，准确占用释放不等于执行结果改成完成。

| 工作包 | 当前状态 |
| --- | --- |
| W00 | 已验收：[施工记录](goals/20261024-1644-w00-bootstrap.md) |
| W01 | 已验收：[施工记录](goals/20261024-1648-w01-protocol-baseline.md) |
| W02 | 已验收：[施工记录](goals/20261024-1653-w02-native-session.md)、[现场证据](docs/validation/w02.md) |
| W03 | 已验收：[施工记录](goals/20261024-2145-w03-interactions-queue.md)，专用入口 V03／V04 通过，原 TUI 反例保留 |
| W04 | 阶段验收完成：[施工记录](goals/20261025-0050-w04-wechat-text.md)，核心真机流程通过，自然过期项经本人确认转入 W08 |
| W05 | 已验收：[施工记录](goals/20261025-0906-w05-project-routing.md)、[真实证据](docs/validation/w05.md) |
| W06 | 已验收：[施工记录](goals/20261025-1702-w06-recovery-delivery.md)、[V07／V08 证据](docs/validation/w06.md) |
| W07 | 已验收：[施工记录](goals/20261025-2134-w07-foreground-operations.md)、[前台操作证据](docs/validation/w07.md) |
| W08 | 545 项整合、本机上线、稳定合并及远端公开交付完成，原生 Goal 已实际 complete，自然失效触发本人明确后置：[施工记录](goals/20261025-2148-w08-product-acceptance.md)、[本轮证据](docs/validation/w08.md#2026-11-01-上下文收尾) |
| IMG01 | 单图范围已验收交付：[施工清单](goals/20261028-1135-image-input.md)，单图真机、388 项离线及交付检查通过，原生 Goal complete，A03 本人后置；[实际证据](docs/validation/image-input.md)、[使用指南](docs/image-input.md) |
| HOST01 | 已验收交付，原生 Goal complete：[施工清单](goals/20261029-1038-host-lifecycle-recovery.md)，A01 至 A12、456 项回归通过，原日常配置已恢复；[证据](docs/validation/host-lifecycle-recovery.md) |
| MD01 | Android 必要范围已验收交付，原生 Goal complete：[施工清单](goals/20261029-1217-wechat-markdown-rendering.md)、[证据](docs/validation/wechat-markdown.md)、[排版规则](docs/wechat-markdown.md)。G00 至 G06／T01 至 T23／A01 至 A12、512 项回归及最终真人闭环通过，日常状态恢复；Mac 完整要求本人后置 |
| PERF01 | 隔离开发验收完成：[施工清单](goals/20261031-2132-performance-optimization.md)、[交付与数据](docs/validation/performance-optimization.md)。G00 至 G07／T01 至 T19／A01 至 A10、537 项回归及自动 SDK／原生通过；开发原生 Goal 已实际 complete，已由 W08 整合为 0.1.0／schema 4，后续本机沿用其能力并继续升级，准确版本见本页当前阶段 |
| REC01 | 已验收交付，原生 Goal complete：[任务准入恢复与项目完整收尾](goals/20261103-0020-admission-recovery-closeout.md)。G00 至 G09／T01 至 T27／A01 至 A12、580 项回归、本机 0.1.1／schema 5、原任务唯一 completed 通过；本轮完整 Git 提交／main 合并／v0.1.1 标签公开推送完成 |
| ASK01 | 0.1.2／schema 6 已本机加载，625 项／真实原生及负载通过；手机双向与 Git 公开归档完成，原生 Goal complete：[清单](goals/20261103-1038-async-question-bridge.md)、[证据](docs/validation/async-questions.md) |
| ENG01 | G00 至 G10／T01 至 T36／A01 至 A14 必要范围通过，原生 Goal 实际 complete；独立 0.1.3 已加载，680 项／原生／性能／保护检查通过，v0.1.3 和双分支已公开同步：[清单](goals/20261103-2356-engineering-hardening.md)、[记录](docs/validation/engineering-hardening.md) |
| AUD01 | 日志候选和原生限制契约已验收，原生 Goal 实际 complete；702 项及真实原生通过；v0.1.4 双分支／标签已公开同步，独立 0.1.4 本机切换及保护核验通过：[清单](goals/20261104-2338-native-diagnostics-rules.md)、[交付记录](docs/validation/native-diagnostics-rules.md) |


## 待办事项

- 0.167.0 后续验收：核心兼容已随 0.1.6 提交、main 合并、推送并部署，712 项及真实冷启动／运行保护通过。新版异步问题动态验收与图片手机整链路仍未完成，保持各自门禁与范围，不把核心通过扩写为全部功能通过。[记录](docs/validation/codex-0167-release.md)。

- 原生中断后的队列继续：0.166.0 专用验收中，一个准确已入队输入在原生 idle 状态保持 queued、零 turn；已准确取消该测试项，没有强制启动或重放。现桥接保留原生队列权威，后续应独立核对客户端暂停／显式继续语义，再决定是否增加受控恢复能力；不混入 ENG01 的性能和制品隔离范围。[阶段记录](docs/validation/engineering-hardening.md)。

- 第三方组合发行边界：iterm2 SDK 保持 GPLv2+。若后续需要承诺完整产品可闭源再发行，须先核清适用条件、取得额外授权或评估替代实现；当前未作该兼容性保证，不影响本项目自有作品采用 MIT。[第三方声明](THIRD_PARTY_NOTICES.md)。

- W08 后续观察：自然上下文失效和实际拒绝后恢复尚未触发，已获本人明确后置，不阻塞当前必要验收；183.069 小时旧值仍被 API 接受。不再预约／续发或推定固定 TTL；后续真实观察须有新授权，跨天调度先验证持久化与重启恢复。[证据](docs/validation/w08.md#2026-11-01-上下文收尾)。

- MD01 后续：Mac 完整排版与复制。本人于 2026-10-31 明确暂时后置，不阻塞本次 Android 交付；现 Mac 4.1.15.22 的复杂代码 M01／M03 仅复制 33／37、25／37 字节，M04 无代码块复制入口，三种括号链接写法均显示多余后缀。已保留原始复制／照片摘要和人工最小复现，恢复时先核对客户端／协议可行性，不沿用 API accepted 冒充通过。[完整证据](docs/validation/wechat-markdown.md)。

- IMG01 后续：同消息图文。本人于 2026-10-29 明确后置，不阻塞本次单图交付；当前客户端把一起发送的图片和文字拆为两条，只有解析覆盖，尚无单条图文真机证据。后续先确认可实际发送的客户端／协议形态，再验证一条原始消息对应一次带图文提交；不得用合成 inbox 或跨消息自动拼接冒充通过。[原 A03 要求](goals/20261028-1135-image-input.md)。

## 最近完成

- 2026-11-30 00:28 `0.2.1` 标准收尾完成：功能提交 `437e6dc` 已在 `dev` 提交、`main` 快进合并并固定 annotated tag `v0.2.1`（`b88c5892`），双分支与标签原子推送至 `origin` 并独立核验一致；本机托管 `local.wx-clawbot` 正常停服（exit 0）并完成 13 表一致性备份后，切换至同一冻结制品 `0.2.1-45f3d49219f6`（`source 5db3be043f68` / `wheel 45f3d49219f6`），1.321 秒恢复运行（PID `86618`、`antigravity: standby`、0 个存活 `agy acp --stdio` 子进程），12 注册项、161 条任务（2 条历史 `unknown`）及 900 条 Outbox 保持完整。[发布与运行](docs/validation/v021-agy-lifecycle-release.md)。

- 2026-11-23 23:20 `0.2.0` 标准收尾完成：功能提交 `d87587e` 已在 `dev` 提交、`main` 快进合并并固定 annotated tag `v0.2.0`（`6422db13`），双分支与标签原子推送至 `origin` 并独立核验一致；本机托管 `local.wx-clawbot` 正常停服并完成 13 表一致性备份后，切换至同一冻结制品 `0.2.0-d7356c74be88`（`source e11a11fb294a` / `wheel d7356c74be88`），1.307 秒恢复 `native`/`antigravity` ready（PID `79593`），12 注册项、161 条任务（2 条历史 `unknown`）及 894 条 Outbox 保持完整。[发布与运行](docs/validation/v020-multi-agent-release.md)。

- 2026-11-23 22:45 V020 多 Agent 架构全面加固与 `0.2.0` 施工完成（`G00`–`G06`）：全部 8 项审查问题闭环（`admission-release` 支持 Antigravity `unknown` 占用审计解锁、`agy` `/model set` 接入 `ControlJournal`、`watch_agy()` 断连清 `catalog.sessions`、支持纯 `agy` 无 `codex_home` 独立启动与 `doctor` 判定、清理死代码 `agent_label()` 与 `list_all_sessions()`、拆分 `agents/antigravity_codec.py` 与 `agents/registry.py`、同步全量专题文档并重渲染视觉检查 F01–F03 SVG、版本号推进至 `0.2.0` 并产出交付归档）；未提交、未推送、未切换正式生产制品。[施工清单](goals/20261123-2225-v020-multi-agent-hardening-and-release.md)、[验证归档](docs/validation/v020-multi-agent-release.md)。

- 2026-11-23 21:50 AGY01 首轮真机联调 5 项修复与深度代码审计加固完成：修复 `/model list` 未跟随已聚焦 `agy` 会话（新增 `/model list [codex|agy]`）；修复 `AntigravityConnection._pump()` 空闲 5 秒因 `TimeoutError` 静默退出及通知与 RPC 返回帧顺序竞态导致文本／图片任务无正文返回；`/sessions` 改为仅列当前活跃 `agy` 会话并过滤 `.tmp` 子目录，引入非聚焦闲置 24 小时内存句柄自动回收（不删磁盘历史）与重启仅恢复上次聚焦 `agy` 会话；在 `/cd ... agy`、`/new agy`、`/focus` 与 `/agy status` 补充 `agy --conversation <uuid>` 电脑接手提示；同步修复深度审计发现的 5 处隐患（Codex `idle()` 检查同项目 `agy` 会话误调 Codex `inspect`、冷启动 Codex 与 `watch_agy()` 恢复竞态、`dispatch()` 同步登记 `turn_tasks` 防极快响应／审批竞态、`_pump()` 单条异常保护与 `agy` 断连清理审批 broker、`/status` 持续展示已启用 Antigravity 状态）。未提交或正式发布。[施工清单](goals/20261122-2143-antigravity-agent-support.md)。

- 2026-11-22 22:11 AGY01 多 Agent 架构与 Antigravity（`agy acp`）后端开发完成：新增 `agents/acp_rpc.py` 与 `agents/antigravity.py`（基于官方 `agy acp --stdio`，零新增第三方依赖），重构多后端 `SessionCatalog`、`Subscriptions`、`Controller`、`Execution`、`NativeControls` 与 `BridgeRuntime` 独立升降级；支持 `default_agent` 配置与 `/cd <项目> [codex|agy]`、`/new [codex|agy] [标题]`、`/agy status`、`/agent status`，覆盖文本／单图入站、`/model` 读写、`/stop` 中断、一次性审批、桥接 FIFO 串行排队与跨 Agent 仓库互斥锁；保持 SQLite schema 6 与路由快照 version 2 不变，同步相关契约与 ADR-12；未提交、未做手机验收、未切换生产独立制品。[施工清单](goals/20261122-2143-antigravity-agent-support.md)。

- 2026-11-18 21:25 Codex 原生版本基线向前自适应改造完成：将静态硬编码全版本白名单升级为 SemVer 向前自适应策略（SUPPORTED_SERVER_VERSIONS 保持历史基线，>= 0.169.0 自动启用高级特性），平滑接入 0.170.0+ 等静默升级版本；native_controls 与 async_questions 同步升级为 SemVer 自适应门禁；引入 WX_CLAWBOT_STRICT_NATIVE_VERSIONS 环境变量支持严格模式；全量离线单元测试 1041 项（净增 5 项针对性单测）、compileall、git diff --check 及 scripts/check.py 全部通过；未提交、未发布、未切换生产独立制品。

- 2026-11-18 18:43 静态审计缺陷修复与工程治理开发完成：依据审计报告及源码二次核实，完成 P0-01（maintain 图片异常穿透）、P0-02/P1-06（retire 超时与 drain 等待排空）、P0-03（临时文件 0o600 权限纵深加固）、P1-01（inflight 集合计数器化）、P1-02（未派发图片 prepared 任务断连恢复）、P1-03（poll 命令 job 异常隔离）；落地 P2-01（execution.py 剥离微信控制逻辑至 execution_control.py）与 P2-02（runtime_state.py 统一 transaction 上下文管理器）；补齐 P3 对应 8 项高价值自动化回归测试（tests/test_audit_remediation.py）。全量离线单元测试 1036 项（净增 8 项）、compileall、git diff --check 及 scripts/check.py 全部通过；保持 SQLite schema 6 与路由快照 version 2，未提交、未发布、未切换生产独立制品。[施工清单](goals/20261118-1823-audit-remediation.md)。

- 2026-11-17 00:29 0.1.15 标准收尾：异步追问修复与必要验收完成，正式包 1028 项／51.716 秒及必需检查、源代码与已验候选仅版本差异通过。提交 94b4152、main 快进、固定 annotated v0.1.15 及双分支／标签原子推送独立核验通过；同一 wheel 正式切换 22.166 秒 ready，13 表备份、旧数据／冻结回执／当前新设置及其他原生进程保持。原项目／目录经正式 API 恢复，输入／观察为空。[记录](docs/validation/async-questions-release.md)。

- 2026-11-15 07:50 0.1.14 标准收尾：会话通知及标准收尾规范随功能提交 8b84d30 交付，main 快进、固定 annotated v0.1.14、双分支／tag 原子推送及独立远端核验通过；本机正式沿用同一已验冻结制品，原数据与未聚焦上下文保持，host／native ready。977 项、专用原生及本人微信实收通过，四个自有测试终端完成清理。[记录](docs/validation/session-notifications.md)。

- 2026-11-15 07:08 标准收尾规范：按本人确认在 AGENTS 定义“完成收尾”等明确指令的一次授权，覆盖 dev 提交、验收定版、main 合并、固定 annotated tag、推送核验、本机同一正式制品切换及结果归档；限定指令优先，讨论／引用／修改规范不触发执行。开发与运维入口仅引用权威规则，本轮未执行 Git 发布或部署。[规则](AGENTS.md#标准收尾)。

- 2026-11-15 06:04 0.1.13 发布与本机切换：可见启动 manifest 修复提交 de4c8dd，main 快进、annotated v0.1.13 及双分支／标签原子推送并独立核验；同一冻结 wheel 正常切换，21.361 秒 host／native ready，旧数据、11 份控制记录、12 注册项和原选择保持。[记录](docs/validation/visible-launch-manifest.md)。

- 2026-11-15 05:38 可见启动 manifest 继承修复：启动命令显式覆盖当前正式 manifest，开发启动清除 GUI 残留；根因、最小实现、回归、F05 派生图及真实单窗口握手完成。该时点尚未提交／部署，后续发布与切换见上一条。[记录](docs/validation/visible-launch-manifest.md)。

- 2026-11-14 22:13 维护制品本机切换完成：复用已验 934 项的 source 4790db2／wheel a73b28b3，版本元数据仍为 0.1.12。正常停服／13 表一致备份后 8.318 秒 host／native ready；实际父子来源、唯一消费者、旧数据／控制／配置／12 注册项和准确选择保持。既有标签／旧制品保留，无迁移、额外原生输入或测试微信消息。[记录](docs/validation/maintenance-deployment.md)。

- 2026-11-14 21:48 残留与原生验证 Git 收尾：19 文件提交 97a8f7e，main 正常快进，双分支原子推送及独立引用核验通过；已有 v0.1.12 标签／本机制品保持，结果文档单独归档。934 项与已测生命周期路径、约 2 GB 分类清理结论齐备。[记录](docs/validation/native-settings-lifecycle.md)。

- 2026-11-14 21:44 0.169.0 原生生命周期收尾：保持订阅关闭 TUI、另一连接归档及 loaded／resume 间归档实测通过；归档后拒绝恢复、独立未加载／唯一启动 turn 及双终端清理核验。分类清理 32 个可重建目录，释放 1999.9 MiB；原始材料、精确制品与备份保留。随后 Git 交付已完成，实际引用见验证记录。[证据](docs/validation/native-settings-lifecycle.md)。

- 2026-11-14 20:51 残留修正：Git 发布／本机部署计数分层，历史验收措辞明确时点，开发安装元数据刷新至 0.1.12，项目列表冗余分支收敛；补充 0.167／0.169 读取途中卸载拒绝且不重试回归。933 项及必需检查通过，保留原文档修改、原件与历史证据；尚未提交／部署，持续订阅卸载竞争仍待确认。[记录](docs/validation/native-controls-release.md)。

- 2026-11-14 15:51 0.1.12 正式本机加载：本人后续授权后等待准确请求轮次终态及空闲，正常备份切换同一冻结 wheel；16.641 秒 ready，实际来源、唯一消费者、旧数据／控制记录／配置／12 注册项与原选择通过。未新增任务、测试消息、迁移、Git 提交或推送。[部署记录](docs/validation/native-controls-release.md)。

- 2026-11-14 14:24 0.1.12 Git 交付：原生命令、0.169.0 兼容及微信输出精简／分组／去重已提交，main 快进合并，固定 annotated v0.1.12 与双分支原子推送并独立核验。932 项／47.572 秒、必需检查、跨文档与公开内容审计通过；本机原临时兼容候选保持，未部署新版。[发布记录](docs/validation/native-controls-release.md)。

- 2026-11-14 10:55 NCM01 验收交付完成：原生命令、统一模型／推理、Fast、账号额度及展示精简／分组／去重，专用原生与本人最终微信四图闭环通过；36 T／16 A／8 D 及文档核对齐备，最终兼容候选临时运行，未提交／正式发布。[结果](docs/validation/codex-0169.md)。

- 2026-11-14 10:16 目标摘要去重补修：本人微信截图复现项目别名／目录名重复，共用渲染仅在两者完全相等时省略目录名，保留不同名称、短号和准确路由。新冻结候选已验，运行中任务及占用保持，不切换／热改在用版本。[记录](docs/validation/codex-0169.md)。

## 最近验证

- 2026-11-30 00:28 `0.2.1` 正式发布与本机部署复核：离线 `scripts/check.py`（1072 项单测 / 58.73 秒）、本机 `agy 1.5.20` 隔离 7 步真机自测（零进程待机、3.153 秒冷启、2.582 秒恢复且上下文无损、临时 `/model set` 不跨进程持久化核实、空闲与手动回收真实退出）及隔离冻结包复测全部通过；独立核对 `origin/dev`、`origin/main` 与 `origin/refs/tags/v0.2.1^{}` 均为 `437e6dc`，既有 tag 未动；停服（exit 0）后 13 表一致性备份（`integrity_check=ok`、外键 0 异常）通过；切换 `0.2.1-45f3d49219f6` 后 1.321 秒就绪（PID `86618`、`cli --version == 0.2.1`、`managed.json` 源码摘要精确一致、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程），12 注册项、161 条任务及 900 条 Outbox 完整保持。[发布与运行](docs/validation/v021-agy-lifecycle-release.md)。

- 2026-11-23 23:20 `0.2.0` 正式发布与本机部署复核：独立核对 `origin/dev`、`origin/main` 与 `origin/refs/tags/v0.2.0^{}` 均为 `d87587e`，既有 tag 未动；停服后 13 表一致性备份（`integrity_check=ok`、外键 0 异常）通过；切换 `0.2.0-d7356c74be88` 后 1.307 秒就绪（PID `79593`、`cli --version == 0.2.0`、`managed.json` 源码摘要与冻结 manifest 精确一致、`native`/`antigravity` ready），12 注册项、161 条任务及 894 条 Outbox 完整保持。[发布与运行](docs/validation/v020-multi-agent-release.md)。

- 2026-11-23 22:45 V020 `0.2.0` 全量验证：离线 `scripts/check.py` 全部通过（1064 项单测、compileall、pip check、git diff --check、documents）；本机 `agy 1.5.14` 隔离 9 步自测（6.5 秒空闲存活、可复制 `sh` 代码块、`/model list`、`/model set` + `ControlJournal` 审计文件、`/sessions`、文本 `V020_LIVE_OK`、64×64 红色 PNG 识别、`admission-release` 释放 `agy` `unknown` 占用、纯 `agy` 无 `codex_home` 独立启动）全部通过；F01–F03 SVG 用隔离 Mermaid CLI 12.2.0 重渲染并逐张视觉核对通过；`0.2.0` 非 editable 冻结包（`source e11a11fb294a` / `wheel d7356c74be88`）版本、隔离包测试与隐私扫描通过。未提交或切换正式生产版本。[归档](docs/validation/v020-multi-agent-release.md)。

- 2026-11-23 21:50 AGY01 二轮修复离线全量与本机 `agy 1.5.14` 隔离复验：离线全量单元测试 1059 项（净增 4 项回归：同帧通知顺序与 `_pump()` 超时存活、24 小时闲置回收与 `.tmp` 过滤、`/model list` 跟随聚焦与活跃列表及电脑接手提示、冷启动 `restore_agy_target()` 与 Codex `idle()` 跨后端检查）及 `scripts/check.py` 全部通过；本机 `agy 1.5.14` 隔离实测在 6.5 秒空闲等待后 `_pump_task` 保持存活，`/cd` 接手提示、`/model list` 返回 Antigravity 目录（Codex 同时在线）、`/model set gemini-3.8-flash low`、`/agy status`、`/sessions` 仅列 1 个活跃会话、文本回复（`AGY_LIVE_OK`）及真实 64x64 红色 PNG 识别（返回「红色」）全部通过。待本人微信二轮实测复核。[施工清单](goals/20261122-2143-antigravity-agent-support.md)。

- 2026-11-22 22:11 AGY01 离线全量与本机 `agy 1.5.14` 隔离动态验证：全量离线单元测试 1055 项（新增 14 项，覆盖 ACP 协议、权限一次性约束、目录越界与 URL 解码、单图、模型读写、中断、崩溃不重放、多 Agent 路由、FIFO 串行、Codex 离线独立运行及同仓库互斥）及 `scripts/check.py`（unittest、compile、dependencies、diff、documents）全部通过；本机 `agy 1.5.14` 隔离临时项目真实运行 `/cd sample-live agy`、`/model list`、`/model set gemini-3.8-flash low`、`/agy status`、多轮文本、单张 PNG 入站、`/stop` 中断与 `/sessions` 全部通过，且实测 `agy --conversation <id>` 互通。未连接真实微信或切换本机生产服务。[施工清单](goals/20261122-2143-antigravity-agent-support.md)。

- 2026-11-18 21:25 原生版本自适应离线全量验证：执行离线单元测试 1041 项（耗时 52.2 秒）0 failure / 0 error，针对性单测验证了 0.170.0 原生握手向前兼容、RPC 特性自适应启用、原生控制/异步追问放行及 WX_CLAWBOT_STRICT_NATIVE_VERSIONS 严格模式阻断；compileall 语法检查通过、git diff --check 无空白违规；scripts/check.py 工程检查（unittest、compile、dependencies、diff、documents）全部通过。仅离线验证，未连接真实原生/微信，未执行 Git 提交或部署。

- 2026-11-18 18:43 静态审计缺陷修复离线全量验证：执行离线单元测试 1036 项（耗时 52.2 秒）0 failure / 0 error，针对性单测验证了图片准备异常隔离、临时文件 0o600 权限加固、并发 dispatch inflight 计数一致性、断连重置未派发图片任务至 received、poll 命令异常隔离、retire 超时吞吐与 drain 等待、occupancy.release_rows 边界防护及 SQLite BEGIN IMMEDIATE 争用隔离；compileall 语法检查通过、git diff --check 无空白违规；scripts/check.py 工程检查（unittest、compile、dependencies、diff、documents）全部通过。仅离线验证，未连接真实原生/微信，未执行 Git 提交或部署。

- 2026-11-17 00:29 0.1.15 发布运行复核：独立核远端双分支／tag 对象及解引用，所有既有 tag 保持；实际 PID／argv／cwd／manifest／安装源码与发布提交、唯一消费者及真实 0.169.0／host ready 通过。13 表完整备份／完整性／外键、旧业务与冻结回执／11 控制记录／12 注册项／2 条历史 unknown、本人当前配置保持；恢复原项目上下文且不恢复输入目标，revision 单调，生产不依赖测试 `.tmp`。无迁移、旧库覆盖、原生输入或额外测试消息。[记录](docs/validation/async-questions-release.md)。

- 2026-11-17 00:09 手机测试清理复核：本人 `/unfocus` 后路由为空，准确 completed／observed／released、完整空队列及最新轮次、launch／PID／启动时间／TTY／cwd／原生身份均核对。仅关闭一个自有终端；独立核进程与终端不存在、其他终端保留、原轮次和空队列保持且未重新加载。桥接不重启、host／native ready、清理前后当前全局配置与桥接配置／凭据保持，产品源码逐文件与已验 manifest 相同。[记录](docs/validation/async-questions-0169.md)。

- 2026-11-16 23:51 微信自由文字闭环：本人两图与准确原生／正式账本证明原问题 options=null、完整问题卡实收、唯一原业务及答案 client、正文摘要一致、observed／completed／released、模型实际采用与最终结果分离。尖括号来自本人答案并原样保留；仅执行一次预定等待命令，无额外测试输入。全局配置较切换基线有差异且来源待确认，清理和整体收尾尚未完成，不把该保护项记作通过。[记录](docs/validation/async-questions-0169.md)。

- 2026-11-16 19:47 异步候选临时加载：本人明确同意后将同一已验 wheel 安装至全新独立目录，准确空闲／正常退出 0／13 表一致性备份后切换，17.895 秒 host／native ready。独立核 PID／argv／cwd／manifest／source、唯一消费者、旧行与冻结回执／11 控制记录／12 注册项／2 历史 unknown 及原选择保持，无迁移、数据恢复覆盖、原生输入或测试微信发送。source c25476ed／wheel e6b1e08da6ee、元数据仍 0.1.14，手机待本人操作，未正式发布。[记录](docs/validation/async-questions-0169.md)。

- 2026-11-16 16:49 异步追问修复：开发树 1028 项／51.920 秒、同一冻结候选 1028 项／51.979 秒及必需检查通过；479 份准确 schema 中异步链路 14 项逐字段核对通过。0.169.0 专用原生双题、唯一补充、切换目标不改投、重复／迟到拒绝及两个自有终端清理通过；独立核原生／SQLite／输入摘要／最终输出／空队列与冻结来源，无真实微信、日常写入或设置变更。手机／加载待授权，整体未验收完成。[记录](docs/validation/async-questions-0169.md)。

- 2026-11-15 07:50 0.1.14 发布运行复核：已提交包文件与冻结 manifest 精确一致，远端双分支及 annotated tag 解引用至 8b84d30；旧 tag 不动。实际 argv／cwd／manifest、managed 来源、非 editable 包及单消费者、host／native ready、账本完整性／外键通过；配置／凭据／全局配置、11 控制记录、12 注册项、2 历史 unknown、旧冻结业务行及原未聚焦上下文保持，无活动占用或待投递。[记录](docs/validation/session-notifications.md)。

- 2026-11-15 07:47 0.1.14 收尾验收：同一冻结制品 977 项／50.256 秒及必需检查、隔离／兼容旧制品保护通过；0.169.0 专用原生、本人微信两条通知截图和四个自有终端清理通过，原未聚焦上下文、旧数据／冻结回执及配置保持。真实 daemon 换代未另行触发；完整源码／制品与公开内容审计无私有值匹配，Git 发布尚在收尾。[记录](docs/validation/session-notifications.md)。

- 2026-11-15 07:09 标准收尾规范核对：AGENTS 的触发语、七步授权、限定指令优先及讨论／引用不触发，与开发／运维入口和既有验收、独立制品、数据保护边界语义核对通过；文档链接／锚点／记录数量及 git diff --check 通过。本轮仅修改规范和对应文档，未执行提交、合并、tag、推送或部署。

- 2026-11-15 06:51 会话通知开发树：原版逻辑两项失败复现，候选 977 项／50.220 秒及编译／依赖／文档／diff 通过；新增 41 项含 39 项通知专项，实际 BridgeRuntime／SQLite／渲染器加合成原生端覆盖断连、重连与换代，不冒充真实原生或手机。无真实消息、原生输入、生产写入或部署。[记录](docs/validation/session-notifications.md)。

- 2026-11-15 06:04 0.1.13 发布部署核验：工作树与同包各 936 项、编译／依赖／文档／diff 通过；远端引用与本地一致。正常停服 exit 0、13 表一致性备份与完整性／外键通过；实际 argv／cwd／manifest、父子来源、单消费者、host／native ready、9 张旧业务表精确、旧回执／unknown／控制记录／注册及原选择保护通过，无迁移／恢复覆盖或测试消息。[记录](docs/validation/visible-launch-manifest.md)。

- 2026-11-15 05:39 可见启动修复验证：最终 936 项／47.415 秒及编译／依赖／文档／diff 通过；iTerm2 保留旧 manifest 时，独立 source a53f4a68／wheel 0eea8337 在 12.070 秒完成 boot、准确进程／TTY／thread 及唯一 completed 握手，仅新增一个自有测试窗口并在空闲后关闭，零微信／生产写入。F05 实际渲染及视觉检查通过。[记录](docs/validation/visible-launch-manifest.md)。

- 2026-11-14 22:13 维护切换实测：实际 argv／cwd／manifest、逐文件摘要／渲染子进程、host／native ready、旧行与冻结回执、控制／配置及原选择独立复验通过；旧进程 exit 0、13 表完整性／外键备份通过，无数据库恢复覆盖。文档／diff 及公开文件／可达历史／制品对照 3633 个私有值的审计通过，产品包保持既有 934 项验证结果。[证据](docs/validation/maintenance-deployment.json)。

- 2026-11-14 21:44 同一冻结维护候选 934 项／47.460 秒及编译／依赖／文档／diff 通过；真实原生 0.169.0 两启动 turn 完成、两归档各一次、零额外输入／微信消息，独立核验自有终端关闭与线程未加载。首轮脚本格式检查失败保留，未重建或重放；配置保护通过。[记录](docs/validation/native-settings-lifecycle.md)。
