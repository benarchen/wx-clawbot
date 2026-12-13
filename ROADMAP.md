# 当前进度

唯一项目进度源。设计文档与施工清单描述范围及要求，不作为完成声明。

## 当前阶段

MVP 与多 Agent（Codex + Antigravity `agy`）基线已正式交付。最近正式发布与本机日常运行均为独立非 editable **`0.2.5`**（SQLite `schema 6`、路由快照 `version 2`，`dev`／`main` 及 annotated `v0.2.5` 已同步，PID `45655`、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程；切换时本机 iTerm2／Codex 未运行且未触碰）。这是一份进度快照，不代表每次读文档均实时探测服务。[0.2.5 验证与发布归档](docs/validation/v025-command-simplification-and-project-sync-release.md)。

- **`0.2.5`（当前正式运行）**：精简微信端命令集（21 个主命令压缩为 13 个 + `/ss`、`/f`、`/uf`，合并 `/agent`、`/agent restart`、`/model fast` 与 `/focus <序号|off>`，彻底移除 `/attach`、`/detach`、`/send` 并保留历史 `observer` 快照兼容，移除 `/projects` 与微信端 `/project check` 并为迁移旧命令提供清晰指引，`/help` 隐藏 `/project add/remove`），同时使微信 `/project` 支持显式刷新总目录第一层自动双向同步（新增自动注册、已删受占用保护自动撤销、底部汇总提示，CLI 保持默认只读并新增 `--sync`）；1102 项离线门禁与冻结包 `0.2.5-ed743495eefd` 168 项隔离核心复测全部通过。
- **`0.2.4`（历史正式版）**：为 `launch_blockers()` 增补失效目录／超时无活进程启动记录精准识别（`STALE_LAUNCH_TTL_SECONDS = 600` + `read_process()` 精确进程核验），解除陈年僵尸可见创建记录对项目撤销与 `/project` 自动清理的永久阻塞，同时严格保留活跃启动与活进程保护；1093 项离线门禁与冻结包 `0.2.4-21434118c7e4` 84 项隔离复测全部通过。
- **`0.2.3`（稳定性与交互修复）**：根治 Codex 离线反复重建控制器引发的协程泄漏与 Antigravity 目标／`/sessions` 丢失、历史失效 `launches/*.json` 阻塞 Codex 恢复及 Codex 断连误报 `agy` 会话（3 项 P0）；新增 `runtime_discovery` 脱敏诊断分类、`/cd` 未就绪前置拦截与别名错误区分、微信 `/project` 刷新受占用保护自动撤销已删除目录与行内代码展示（CLI 默认只读并新增 `--prune`）、重构 `/status` 分层卡片并对齐 `agy` 短 ID 与首条任务自动标题。[0.2.3 归档](docs/validation/v023-runtime-stability-and-ux-release.md)。
- **`0.2.2`（迭代前全面体检整改）**：根治 Antigravity 跨空闲回收／重启／崩溃复用失效 `InteractionBroker` 与 SQLite 唯一代次冲突（P0），修复 7 项生命周期／异常处理 P1 与 5 项 P2／精简项，重构 `AGENTS.md` 并对齐全部 23 份现行文档与 F02／F03 派生图。[0.2.2 归档](docs/validation/v022-pre-iteration-remediation-release.md)。
- **`0.2.1`（零常驻待机里程碑）**：新增 `agents/antigravity_manager.py`，实现启动零进程 `standby`、并发单飞按需拉起、5 分钟空闲回收（`WX_CLAWBOT_AGY_IDLE_TTL`）、40 分钟安全间隙轮换（`WX_CLAWBOT_AGY_MAX_LIFETIME`）与 `/agy restart`，根治后台旧 `agy` 子进程 55 分钟 OAuth 续期覆写 macOS Keychain 账号问题。[0.2.1 归档](docs/validation/v021-agy-lifecycle-release.md)。
- **`0.2.0`（多 Agent 里程碑）**：建立 Codex 与 Antigravity 并行独立运行与对称治理（纯 `agy` 无 Codex 独立启动、统一 `ControlJournal`、`admission-release` 支持 Antigravity `unknown` 审计解锁、单图入站与 `agy --conversation <uuid>` 续接）。[施工清单](docs/archive/goals/20261123-2225-v020-multi-agent-hardening-and-release.md)、[发布归档](docs/validation/v020-multi-agent-release.md)。
- **历史正式版本（`0.1.0`--`0.1.17`）**：W00--W08、IMG01、HOST01、MD01（Android）、PERF01、REC01、ASK01、ENG01、AUD01、TGT01／TGT02、DOC01、PRJ01、NCM01、会话通知、异步追问修复、AUD02 审计治理与 Codex SemVer 向前自适应均已交付，逐版本交付与本机切换证据统一归档于[本机交付索引](docs/validation/local-release.md)，不再堆入当前阶段。

## 交付状态与运行说明

- W00 至 W08、IMG01 单图、HOST01、MD01 Android 必要范围、PERF01、REC01、ASK01、ENG01、AUD01、冷启动、TGT01／TGT02、DOC01、PRJ01、NCM01、AUD02 与 AGY01／V020／0.2.1 已按各自确认范围交付；不扩写为所有客户端、原生版本和交互全部通过。
- 长期分版本发布与本机证据见[本机交付索引](docs/validation/local-release.md)和各带日期记录；自有 MIT 及第三方原许可已公开同步，组合发行边界见[第三方声明](THIRD_PARTY_NOTICES.md)。历史 `unknown` 保留，准确占用释放不等于执行结果改成完成。
- 下表保留初始工作包（W00--AUD01）及后续主要里程碑验收入口索引，后置范围见待办。

| 工作包 | 当前状态 |
| --- | --- |
| W00 | 已验收：[施工记录](docs/archive/goals/20261024-1644-w00-bootstrap.md) |
| W01 | 已验收：[施工记录](docs/archive/goals/20261024-1648-w01-protocol-baseline.md) |
| W02 | 已验收：[施工记录](docs/archive/goals/20261024-1653-w02-native-session.md)、[现场证据](docs/validation/w02.md) |
| W03 | 已验收：[施工记录](docs/archive/goals/20261024-2145-w03-interactions-queue.md)，专用入口 V03／V04 通过，原 TUI 反例保留 |
| W04 | 阶段验收完成：[施工记录](docs/archive/goals/20261025-0050-w04-wechat-text.md)，核心真机流程通过，自然过期项经本人确认转入 W08 |
| W05 | 已验收：[施工记录](docs/archive/goals/20261025-0906-w05-project-routing.md)、[真实证据](docs/validation/w05.md) |
| W06 | 已验收：[施工记录](docs/archive/goals/20261025-1702-w06-recovery-delivery.md)、[V07／V08 证据](docs/validation/w06.md) |
| W07 | 已验收：[施工记录](docs/archive/goals/20261025-2134-w07-foreground-operations.md)、[前台操作证据](docs/validation/w07.md) |
| W08 | 545 项整合、本机上线、稳定合并及远端公开交付完成，原生 Goal 已实际 complete，自然失效触发本人明确后置：[施工记录](docs/archive/goals/20261025-2148-w08-product-acceptance.md)、[本轮证据](docs/validation/w08.md#2026-11-01-上下文收尾) |
| IMG01 | 单图范围已验收交付：[施工清单](docs/archive/goals/20261028-1135-image-input.md)，单图真机、388 项离线及交付检查通过，原生 Goal complete，A03 本人后置；[实际证据](docs/validation/image-input.md)、[使用指南](docs/image-input.md) |
| HOST01 | 已验收交付，原生 Goal complete：[施工清单](docs/archive/goals/20261029-1038-host-lifecycle-recovery.md)，A01 至 A12、456 项回归通过，原日常配置已恢复；[证据](docs/validation/host-lifecycle-recovery.md) |
| MD01 | Android 必要范围已验收交付，原生 Goal complete：[施工清单](docs/archive/goals/20261029-1217-wechat-markdown-rendering.md)、[证据](docs/validation/wechat-markdown.md)、[排版规则](docs/wechat-markdown.md)。G00 至 G06／T01 至 T23／A01 至 A12、512 项回归及最终真人闭环通过，日常状态恢复；Mac 完整要求本人后置 |
| PERF01 | 隔离开发验收完成：[施工清单](docs/archive/goals/20261031-2132-performance-optimization.md)、[交付与数据](docs/validation/performance-optimization.md)。G00 至 G07／T01 至 T19／A01 至 A10、537 项回归及自动 SDK／原生通过；开发原生 Goal 已实际 complete，已由 W08 整合为 0.1.0／schema 4，后续本机沿用其能力并继续升级，准确版本见本页当前阶段 |
| REC01 | 已验收交付，原生 Goal complete：[任务准入恢复与项目完整收尾](docs/archive/goals/20261103-0020-admission-recovery-closeout.md)。G00 至 G09／T01 至 T27／A01 至 A12、580 项回归、本机 0.1.1／schema 5、原任务唯一 completed 通过；本轮完整 Git 提交／main 合并／v0.1.1 标签公开推送完成 |
| ASK01 | 0.1.2／schema 6 已本机加载，625 项／真实原生及负载通过；手机双向与 Git 公开归档完成，原生 Goal complete：[清单](docs/archive/goals/20261103-1038-async-question-bridge.md)、[证据](docs/validation/async-questions.md) |
| ENG01 | G00 至 G10／T01 至 T36／A01 至 A14 必要范围通过，原生 Goal 实际 complete；独立 0.1.3 已加载，680 项／原生／性能／保护检查通过，v0.1.3 和双分支已公开同步：[清单](docs/archive/goals/20261103-2356-engineering-hardening.md)、[记录](docs/validation/engineering-hardening.md) |
| AUD01 | 已验收交付（0.1.4）：[清单](docs/archive/goals/20261104-2338-native-diagnostics-rules.md)、[交付记录](docs/validation/native-diagnostics-rules.md) |
| TGT02 / DOC01 / PRJ01 / NCM01 | 已验收交付（0.1.8--0.1.12）：无页脚身份、文档整理、双端项目管理、原生控制命令；见[本机交付索引](docs/validation/local-release.md) |
| 0.1.13--0.1.17 | 已验收交付：可见启动 manifest、会话通知、异步追问修复、AUD02 审计治理、Codex SemVer 向前自适应；见[本机交付索引](docs/validation/local-release.md) |
| AGY01 / V020 / 0.2.1--0.2.5 | 已验收交付（0.2.0--0.2.5）：多 Agent 架构、Antigravity 零常驻待机／空闲回收、迭代前体检整改、Codex 离线稳定性／项目管理／诊断优化、失效启动阻塞解除与微信命令精简／`/project` 总目录自动双向同步；[V020 清单](docs/archive/goals/20261123-2225-v020-multi-agent-hardening-and-release.md)、[0.2.0 发布](docs/validation/v020-multi-agent-release.md)、[0.2.1 发布](docs/validation/v021-agy-lifecycle-release.md)、[0.2.2 发布](docs/validation/v022-pre-iteration-remediation-release.md)、[0.2.3 发布](docs/validation/v023-runtime-stability-and-ux-release.md)、[0.2.4 发布](docs/validation/v024-stale-launch-blocker-release.md)、[0.2.5 发布](docs/validation/v025-command-simplification-and-project-sync-release.md) |


## 待办事项

- 0.167.0 后续验收：核心兼容已随 0.1.6 提交、main 合并、推送并部署，712 项及真实冷启动／运行保护通过。新版异步问题动态验收与图片手机整链路仍未完成，保持各自门禁与范围，不把核心通过扩写为全部功能通过。[记录](docs/validation/codex-0167-release.md)。

- 原生中断后的队列继续：0.166.0 专用验收中，一个准确已入队输入在原生 idle 状态保持 queued、零 turn；已准确取消该测试项，没有强制启动或重放。现桥接保留原生队列权威，后续应独立核对客户端暂停／显式继续语义，再决定是否增加受控恢复能力；不混入 ENG01 的性能和制品隔离范围。[阶段记录](docs/validation/engineering-hardening.md)。

- 第三方组合发行边界：iterm2 SDK 保持 GPLv2+。若后续需要承诺完整产品可闭源再发行，须先核清适用条件、取得额外授权或评估替代实现；当前未作该兼容性保证，不影响本项目自有作品采用 MIT。[第三方声明](THIRD_PARTY_NOTICES.md)。

- W08 后续观察：自然上下文失效和实际拒绝后恢复尚未触发，已获本人明确后置，不阻塞当前必要验收；183.069 小时旧值仍被 API 接受。不再预约／续发或推定固定 TTL；后续真实观察须有新授权，跨天调度先验证持久化与重启恢复。[证据](docs/validation/w08.md#2026-11-01-上下文收尾)。

- MD01 后续：Mac 完整排版与复制。本人于 2026-10-31 明确暂时后置，不阻塞本次 Android 交付；现 Mac 4.1.15.22 的复杂代码 M01／M03 仅复制 33／37、25／37 字节，M04 无代码块复制入口，三种括号链接写法均显示多余后缀。已保留原始复制／照片摘要和人工最小复现，恢复时先核对客户端／协议可行性，不沿用 API accepted 冒充通过。[完整证据](docs/validation/wechat-markdown.md)。

- IMG01 后续：同消息图文。本人于 2026-10-29 明确后置，不阻塞本次单图交付；当前客户端把一起发送的图片和文字拆为两条，只有解析覆盖，尚无单条图文真机证据。后续先确认可实际发送的客户端／协议形态，再验证一条原始消息对应一次带图文提交；不得用合成 inbox 或跨消息自动拼接冒充通过。[原 A03 要求](docs/archive/goals/20261028-1135-image-input.md)。

## 最近完成

- 2026-12-14 00:40 `AGENTS.md` 规范重构与 Git 收尾：重组 [AGENTS.md](AGENTS.md) 章节层次（拆分工程环境与文档、微信路由与项目管理、队列／占用与宿主三节，并将标准收尾改为 4 阶段有序清单，保留 `#标准收尾` 锚点、一次授权语义与全部 5 条项目红线）；对照源码与契约校准 `/project` 及本机 CLI `project list --sync` 同步入口、`/model list` 的 Antigravity 无缓存聚焦条件，以及 `agy` 空闲／手动回收与最长存活时间安全间隙轮换边界。本次仅改动规范与进度文档，零运行时代码变更，按本人确认仅执行 Git 收尾，保持 `v0.2.5` 标签与本机 `0.2.5` 正式制品不变。

- 2026-12-05 00:38 `0.2.5` 标准收尾完成：微信命令精简（21 -> 13 个主命令）与 `/project` 总目录自动双向同步提交 `9b9ba20` 已在 `dev` 提交、`main` 快进合并并固定 annotated tag `v0.2.5`（`a8d66cc8`），双分支与标签原子推送至 `origin` 并独立核验一致（既有 `v0.2.4` 等 tag 未动）；本机托管 `local.wx-clawbot` 正常停服（exit 0）并完成 13 表一致性备份后，切换至同一冻结制品 `0.2.5-ed743495eefd`（`source cf6c9bb045fd` / `wheel ed743495eefd`），0.967 秒启动恢复并稳定运行（PID `45655`、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程），9 注册项、11 份控制记录、170 条任务（2 条历史 `unknown`）及 987 条 Outbox 保持完整。[发布与运行](docs/validation/v025-command-simplification-and-project-sync-release.md)。

- 2026-12-04 00:40 目录归档、`workflows/` 沉淀与 `AGENTS.md` 精简（仅 `dev` 本地提交）：将根目录 26 份历史 Goal 归档迁至 `docs/archive/goals/` 并同步 32 份文档共 61 处链接；24 个单元测试文件的临时目录统一收口至被忽略的测试根并清理 23 个历史空壳；新建 [workflows/](workflows/README.md) 沉淀[标准收尾](workflows/release-closeout.md)与[真实原生／真机验收](workflows/live-acceptance.md) SOP；精简 [AGENTS.md](AGENTS.md)（109 行 / 10.2 KB，保留 `#标准收尾` 锚点与全部红线）并同步 `docs/README.md`、`docs/development.md` 与 `scripts/check.py`（纳入 `workflows/` 校验、跳过 `docs/archive/` 旧链）。未修改 `src/wx_clawbot/` 运行时代码，未推远端、未合并 `main`、未发版或切换本机正式制品。

- 2026-12-01 23:58 `0.2.4` 标准收尾完成：失效可见创建记录阻塞解除提交 `6316bfa` 已在 `dev` 提交、`main` 快进合并并固定 annotated tag `v0.2.4`（`a42e85ad`），双分支与标签原子推送至 `origin` 并独立核验一致（既有 `v0.2.3` 等 tag 未动）；本机托管 `local.wx-clawbot` 正常停服并完成 13 表一致性备份后，切换至同一冻结制品 `0.2.4-21434118c7e4`（`source df1582e21af1` / `wheel 21434118c7e4`），1.250 秒启动恢复并稳定运行（PID `85242`、`host: ready`、`native: ready`、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程），10 注册项、11 份控制意图记录、161 条任务（2 条历史 `unknown`）及 953 条 Outbox 保持完整。[发布与运行](docs/validation/v024-stale-launch-blocker-release.md)。

- 2026-12-01 23:00 `0.2.3` 标准收尾完成：功能与文档提交 `89a7cd6` 已在 `dev` 提交、`main` 快进合并并固定 annotated tag `v0.2.3`（`970bb57a`），双分支与标签原子推送至 `origin` 并独立核验一致（既有 `v0.2.2` 等 tag 未动）；本机托管 `local.wx-clawbot` 正常停服并完成 13 表一致性备份后，切换至同一冻结制品 `0.2.3-f49a957dfcf3`（`source 44a328a2ce5c` / `wheel f49a957dfcf3`），1.280 秒恢复运行并连通本机 Codex `0.172.0` daemon（PID `20096`、`host: ready`、`native: ready`、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程），12 注册项、11 份控制意图记录、161 条任务（2 条历史 `unknown`）及 949 条 Outbox 保持完整。[发布与运行](docs/validation/v023-runtime-stability-and-ux-release.md)。

- 2026-12-01 07:49 `0.2.2` 标准收尾完成：功能与文档提交 `944e746` 已在 `dev` 提交、`main` 快进合并并固定 annotated tag `v0.2.2`（`67a4952a`），双分支与标签原子推送至 `origin` 并独立核验一致（既有 `v0.2.1` 等 tag 未动）；本机托管 `local.wx-clawbot` 正常停服并完成 13 表一致性备份后，切换至同一冻结制品 `0.2.2-4e1682eedabc`（`source ea5b2077976f` / `wheel 4e1682eedabc`），0.299 秒恢复运行（PID `49962`、`antigravity: standby`、0 个存活 `agy acp --stdio` 子进程），12 注册项、11 份控制意图记录、161 条任务（2 条历史 `unknown`）及 901 条 Outbox 保持完整。[发布与运行](docs/validation/v022-pre-iteration-remediation-release.md)。

- 2026-11-30 00:28 `0.2.1` 标准收尾完成：功能提交 `437e6dc` 已在 `dev` 提交、`main` 快进合并并固定 annotated tag `v0.2.1`（`b88c5892`），双分支与标签原子推送至 `origin` 并独立核验一致；本机托管 `local.wx-clawbot` 正常停服（exit 0）并完成 13 表一致性备份后，切换至同一冻结制品 `0.2.1-45f3d49219f6`（`source 5db3be043f68` / `wheel 45f3d49219f6`），1.321 秒恢复运行（PID `86618`、`antigravity: standby`、0 个存活 `agy acp --stdio` 子进程），12 注册项、161 条任务（2 条历史 `unknown`）及 900 条 Outbox 保持完整。[发布与运行](docs/validation/v021-agy-lifecycle-release.md)。

- 2026-11-23 23:20 `0.2.0` 标准收尾完成：功能提交 `d87587e` 已在 `dev` 提交、`main` 快进合并并固定 annotated tag `v0.2.0`（`6422db13`），双分支与标签原子推送至 `origin` 并独立核验一致；本机托管 `local.wx-clawbot` 正常停服并完成 13 表一致性备份后，切换至同一冻结制品 `0.2.0-d7356c74be88`（`source e11a11fb294a` / `wheel d7356c74be88`），1.307 秒恢复 `native`/`antigravity` ready（PID `79593`），12 注册项、161 条任务（2 条历史 `unknown`）及 894 条 Outbox 保持完整。[发布与运行](docs/validation/v020-multi-agent-release.md)。

- 2026-11-23 22:45 V020 多 Agent 架构全面加固与 `0.2.0` 施工完成（`G00`–`G06`）：全部 8 项审查问题闭环（`admission-release` 支持 Antigravity `unknown` 占用审计解锁、`agy` `/model set` 接入 `ControlJournal`、`watch_agy()` 断连清 `catalog.sessions`、支持纯 `agy` 无 `codex_home` 独立启动与 `doctor` 判定、清理死代码 `agent_label()` 与 `list_all_sessions()`、拆分 `agents/antigravity_codec.py` 与 `agents/registry.py`、同步全量专题文档并重渲染视觉检查 F01–F03 SVG、版本号推进至 `0.2.0` 并产出交付归档）；未提交、未推送、未切换正式生产制品。[施工清单](docs/archive/goals/20261123-2225-v020-multi-agent-hardening-and-release.md)、[验证归档](docs/validation/v020-multi-agent-release.md)。

- 2026-11-23 21:50 AGY01 首轮真机联调 5 项修复与深度代码审计加固完成：修复 `/model list` 未跟随已聚焦 `agy` 会话（新增 `/model list [codex|agy]`）；修复 `AntigravityConnection._pump()` 空闲 5 秒因 `TimeoutError` 静默退出及通知与 RPC 返回帧顺序竞态导致文本／图片任务无正文返回；`/sessions` 改为仅列当前活跃 `agy` 会话并过滤 `.tmp` 子目录，引入非聚焦闲置 24 小时内存句柄自动回收（不删磁盘历史）与重启仅恢复上次聚焦 `agy` 会话；在 `/cd ... agy`、`/new agy`、`/focus` 与 `/agy status` 补充 `agy --conversation <uuid>` 电脑接手提示；同步修复深度审计发现的 5 处隐患（Codex `idle()` 检查同项目 `agy` 会话误调 Codex `inspect`、冷启动 Codex 与 `watch_agy()` 恢复竞态、`dispatch()` 同步登记 `turn_tasks` 防极快响应／审批竞态、`_pump()` 单条异常保护与 `agy` 断连清理审批 broker、`/status` 持续展示已启用 Antigravity 状态）。未提交或正式发布。[施工清单](docs/archive/goals/20261122-2143-antigravity-agent-support.md)。

- 2026-11-22 22:11 AGY01 多 Agent 架构与 Antigravity（`agy acp`）后端开发完成：新增 `agents/acp_rpc.py` 与 `agents/antigravity.py`（基于官方 `agy acp --stdio`，零新增第三方依赖），重构多后端 `SessionCatalog`、`Subscriptions`、`Controller`、`Execution`、`NativeControls` 与 `BridgeRuntime` 独立升降级；支持 `default_agent` 配置与 `/cd <项目> [codex|agy]`、`/new [codex|agy] [标题]`、`/agy status`、`/agent status`，覆盖文本／单图入站、`/model` 读写、`/stop` 中断、一次性审批、桥接 FIFO 串行排队与跨 Agent 仓库互斥锁；保持 SQLite schema 6 与路由快照 version 2 不变，同步相关契约与 ADR-12；未提交、未做手机验收、未切换生产独立制品。[施工清单](docs/archive/goals/20261122-2143-antigravity-agent-support.md)。

- 2026-11-18 21:25 Codex 原生版本基线向前自适应改造完成：将静态硬编码全版本白名单升级为 SemVer 向前自适应策略（SUPPORTED_SERVER_VERSIONS 保持历史基线，>= 0.169.0 自动启用高级特性），平滑接入 0.170.0+ 等静默升级版本；native_controls 与 async_questions 同步升级为 SemVer 自适应门禁；引入 WX_CLAWBOT_STRICT_NATIVE_VERSIONS 环境变量支持严格模式；全量离线单元测试 1041 项（净增 5 项针对性单测）、compileall、git diff --check 及 scripts/check.py 全部通过；未提交、未发布、未切换生产独立制品。

- 2026-11-18 18:43 静态审计缺陷修复与工程治理开发完成：依据审计报告及源码二次核实，完成 P0-01（maintain 图片异常穿透）、P0-02/P1-06（retire 超时与 drain 等待排空）、P0-03（临时文件 0o600 权限纵深加固）、P1-01（inflight 集合计数器化）、P1-02（未派发图片 prepared 任务断连恢复）、P1-03（poll 命令 job 异常隔离）；落地 P2-01（execution.py 剥离微信控制逻辑至 execution_control.py）与 P2-02（runtime_state.py 统一 transaction 上下文管理器）；补齐 P3 对应 8 项高价值自动化回归测试（tests/test_audit_remediation.py）。全量离线单元测试 1036 项（净增 8 项）、compileall、git diff --check 及 scripts/check.py 全部通过；保持 SQLite schema 6 与路由快照 version 2，未提交、未发布、未切换生产独立制品。[施工清单](docs/archive/goals/20261118-1823-audit-remediation.md)。

- 2026-11-17 00:29 0.1.15 标准收尾：异步追问修复与必要验收完成，正式包 1028 项／51.716 秒及必需检查、源代码与已验候选仅版本差异通过。提交 94b4152、main 快进、固定 annotated v0.1.15 及双分支／标签原子推送独立核验通过；同一 wheel 正式切换 22.166 秒 ready，13 表备份、旧数据／冻结回执／当前新设置及其他原生进程保持。原项目／目录经正式 API 恢复，输入／观察为空。[记录](docs/validation/async-questions-release.md)。

- 2026-11-15 07:50 0.1.14 标准收尾：会话通知及标准收尾规范随功能提交 8b84d30 交付，main 快进、固定 annotated v0.1.14、双分支／tag 原子推送及独立远端核验通过；本机正式沿用同一已验冻结制品，原数据与未聚焦上下文保持，host／native ready。977 项、专用原生及本人微信实收通过，四个自有测试终端完成清理。[记录](docs/validation/session-notifications.md)。

- 2026-11-15 07:08 标准收尾规范：按本人确认在 AGENTS 定义“完成收尾”等明确指令的一次授权，覆盖 dev 提交、验收定版、main 合并、固定 annotated tag、推送核验、本机同一正式制品切换及结果归档；限定指令优先，讨论／引用／修改规范不触发执行。开发与运维入口仅引用权威规则，本轮未执行 Git 发布或部署。[规则](AGENTS.md#标准收尾)。

- 2026-11-15 06:04 0.1.13 发布与本机切换：可见启动 manifest 修复提交 de4c8dd，main 快进、annotated v0.1.13 及双分支／标签原子推送并独立核验；同一冻结 wheel 正常切换，21.361 秒 host／native ready，旧数据、11 份控制记录、12 注册项和原选择保持。[记录](docs/validation/visible-launch-manifest.md)。

- 2026-11-15 05:38 可见启动 manifest 继承修复：启动命令显式覆盖当前正式 manifest，开发启动清除 GUI 残留；根因、最小实现、回归、F05 派生图及真实单窗口握手完成。该时点尚未提交／部署，后续发布与切换见上一条。[记录](docs/validation/visible-launch-manifest.md)。

- 2026-11-14 22:13 维护制品本机切换完成：复用已验 934 项的 source 4790db2／wheel a73b28b3，版本元数据仍为 0.1.12。正常停服／13 表一致备份后 8.318 秒 host／native ready；实际父子来源、唯一消费者、旧数据／控制／配置／12 注册项和准确选择保持。既有标签／旧制品保留，无迁移、额外原生输入或测试微信消息。[记录](docs/validation/maintenance-deployment.md)。

- 2026-11-14 21:48 残留与原生验证 Git 收尾：19 文件提交 97a8f7e，main 正常快进，双分支原子推送及独立引用核验通过；已有 v0.1.12 标签／本机制品保持，结果文档单独归档。934 项与已测生命周期路径、约 2 GB 分类清理结论齐备。[记录](docs/validation/native-settings-lifecycle.md)。

## 最近验证

- 2026-12-14 00:40 `AGENTS.md` 重构离线文档与规范核验：完成多轮只读交叉审查及源码核对（`cli.py`、`native_controls.py`、`antigravity_manager.py` 与 `test_antigravity_manager.py`）；执行 `scripts/check.py` 的 `documents` 检查（本地路径、标题锚点与 ROADMAP 20 条上限）、`test_engineering_check.py` 定向单测、`git diff --check` 与公开隐私自检全部通过。仅文档与离线核验，零微信发送、零真实原生提交、零生产写入，未触碰 `v0.2.5` 标签或本机运行态。

- 2026-12-05 00:38 `0.2.5` 正式发布与本机部署复核：离线 `scripts/check.py`（1102 项单测 / 55.84 秒、0 失败／0 跳过）及冻结包 `0.2.5-ed743495eefd` 隔离校验与 168 项核心复测全部通过；独立核对 `origin/dev`、`origin/main` 与 `origin/refs/tags/v0.2.5^{}` 均为 `9b9ba20`，既有 tag 未动；停服（exit 0）后 13 表一致性备份（`integrity_check=ok`、外键 0 异常）通过；切换 `0.2.5-ed743495eefd` 后 0.967 秒启动恢复并稳定运行（PID `45655`、`cwd` 指向新制品目录、`cli --version == 0.2.5`、`managed.json` 源码摘要 `cf6c9bb045fd` 精确一致、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程），9 注册项、11 份控制记录、170 条任务及 987 条 Outbox 完整保持；未发自动化微信消息，手机端实测留待本人操作。[发布与运行](docs/validation/v025-command-simplification-and-project-sync-release.md)。

- 2026-12-04 00:40 目录重构与工作流沉淀离线全量验证：执行 `scripts/check.py` 全部通过（1095 项离线单元测试 / 57.14 秒、含 `test_engineering_check.py` 新增 2 项回归、0 失败／0 跳过，`compileall`、`pip check`、`git diff --check` 与 `documents` 全绿）；核对 `AGENTS.md`、`README.md`、`ROADMAP.md` 与 `workflows/` 零占位符残留，且全量单测结束后临时目录顶层无新空壳逃逸。仅离线验证，零微信发送、零真实原生提交、零生产写入，未推远端或切换本机 0.2.4 运行态。

- 2026-12-01 23:58 `0.2.4` 正式发布与本机部署复核：离线 `scripts/check.py`（1093 项单测 / 55.16 秒、0 失败／0 跳过）及冻结包 `0.2.4-21434118c7e4` 隔离校验与 84 项核心复测全部通过；独立核对 `origin/dev`、`origin/main` 与 `origin/refs/tags/v0.2.4^{}` 均为 `6316bfa`，既有 tag 未动；停服后 13 表一致性备份（`integrity_check=ok`、外键 0 异常）通过；切换 `0.2.4-21434118c7e4` 后 1.250 秒启动恢复并稳定运行（PID `85242`、`cli --version == 0.2.4`、`managed.json` 源码摘要 `df1582e21af1` 精确一致、`host: ready`、`native: ready`、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程），10 注册项、11 份控制记录、161 条任务及 953 条 Outbox 完整保持。[发布与运行](docs/validation/v024-stale-launch-blocker-release.md)。

- 2026-12-01 23:00 `0.2.3` 正式发布与本机部署复核：离线 `scripts/check.py`（1092 项单测 / 54.82 秒、0 失败／0 跳过）及冻结包 `0.2.3-f49a957dfcf3` 隔离校验与 49 项核心复测全部通过；独立核对 `origin/dev`、`origin/main` 与 `origin/refs/tags/v0.2.3^{}` 均为 `89a7cd6`，既有 tag 未动；停服后 13 表一致性备份（`integrity_check=ok`、外键 0 异常）通过；切换 `0.2.3-f49a957dfcf3` 后 1.280 秒恢复并连通本机 Codex `0.172.0`（PID `20096`、`cli --version == 0.2.3`、`managed.json` 源码摘要 `44a328a2ce5c` 精确一致、`host: ready`、`native: ready`、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程、CPU `0.5%`），12 注册项、11 份控制记录、161 条任务及 949 条 Outbox 完整保持。[发布与运行](docs/validation/v023-runtime-stability-and-ux-release.md)。

- 2026-12-01 07:49 `0.2.2` 正式发布与本机部署复核：离线 `scripts/check.py`（1081 项单测 / 61.15 秒、0 失败／0 跳过）及冻结包 `0.2.2-4e1682eedabc` 隔离校验与 38 项核心复测全部通过；Mermaid CLI 12.2.0 重渲染 `architecture-F02.svg`／`F03.svg` 视觉核查通过；独立核对 `origin/dev`、`origin/main` 与 `origin/refs/tags/v0.2.2^{}` 均为 `944e746`，既有 tag 未动；停服后 13 表一致性备份（`integrity_check=ok`、外键 0 异常）通过；切换 `0.2.2-4e1682eedabc` 后 0.299 秒运行（PID `49962`、`cli --version == 0.2.2`、`managed.json` 源码摘要 `ea5b2077976f` 精确一致、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程），12 注册项、11 份控制记录、161 条任务及 901 条 Outbox 完整保持。[发布与运行](docs/validation/v022-pre-iteration-remediation-release.md)。

- 2026-11-30 00:28 `0.2.1` 正式发布与本机部署复核：离线 `scripts/check.py`（1072 项单测 / 58.73 秒）、本机 `agy 1.5.20` 隔离 7 步真机自测（零进程待机、3.153 秒冷启、2.582 秒恢复且上下文无损、临时 `/model set` 不跨进程持久化核实、空闲与手动回收真实退出）及隔离冻结包复测全部通过；独立核对 `origin/dev`、`origin/main` 与 `origin/refs/tags/v0.2.1^{}` 均为 `437e6dc`，既有 tag 未动；停服（exit 0）后 13 表一致性备份（`integrity_check=ok`、外键 0 异常）通过；切换 `0.2.1-45f3d49219f6` 后 1.321 秒就绪（PID `86618`、`cli --version == 0.2.1`、`managed.json` 源码摘要精确一致、`antigravity: standby`、0 个存活 `agy acp --stdio` 进程），12 注册项、161 条任务及 900 条 Outbox 完整保持。[发布与运行](docs/validation/v021-agy-lifecycle-release.md)。

- 2026-11-23 23:20 `0.2.0` 正式发布与本机部署复核：独立核对 `origin/dev`、`origin/main` 与 `origin/refs/tags/v0.2.0^{}` 均为 `d87587e`，既有 tag 未动；停服后 13 表一致性备份（`integrity_check=ok`、外键 0 异常）通过；切换 `0.2.0-d7356c74be88` 后 1.307 秒就绪（PID `79593`、`cli --version == 0.2.0`、`managed.json` 源码摘要与冻结 manifest 精确一致、`native`/`antigravity` ready），12 注册项、161 条任务及 894 条 Outbox 完整保持。[发布与运行](docs/validation/v020-multi-agent-release.md)。

- 2026-11-23 22:45 V020 `0.2.0` 全量验证：离线 `scripts/check.py` 全部通过（1064 项单测、compileall、pip check、git diff --check、documents）；本机 `agy 1.5.14` 隔离 9 步自测（6.5 秒空闲存活、可复制 `sh` 代码块、`/model list`、`/model set` + `ControlJournal` 审计文件、`/sessions`、文本 `V020_LIVE_OK`、64×64 红色 PNG 识别、`admission-release` 释放 `agy` `unknown` 占用、纯 `agy` 无 `codex_home` 独立启动）全部通过；F01–F03 SVG 用隔离 Mermaid CLI 12.2.0 重渲染并逐张视觉核对通过；`0.2.0` 非 editable 冻结包（`source e11a11fb294a` / `wheel d7356c74be88`）版本、隔离包测试与隐私扫描通过。未提交或切换正式生产版本。[归档](docs/validation/v020-multi-agent-release.md)。

- 2026-11-23 21:50 AGY01 二轮修复离线全量与本机 `agy 1.5.14` 隔离复验：离线全量单元测试 1059 项（净增 4 项回归：同帧通知顺序与 `_pump()` 超时存活、24 小时闲置回收与 `.tmp` 过滤、`/model list` 跟随聚焦与活跃列表及电脑接手提示、冷启动 `restore_agy_target()` 与 Codex `idle()` 跨后端检查）及 `scripts/check.py` 全部通过；本机 `agy 1.5.14` 隔离实测在 6.5 秒空闲等待后 `_pump_task` 保持存活，`/cd` 接手提示、`/model list` 返回 Antigravity 目录（Codex 同时在线）、`/model set gemini-3.8-flash low`、`/agy status`、`/sessions` 仅列 1 个活跃会话、文本回复（`AGY_LIVE_OK`）及真实 64x64 红色 PNG 识别（返回「红色」）全部通过。待本人微信二轮实测复核。[施工清单](docs/archive/goals/20261122-2143-antigravity-agent-support.md)。

- 2026-11-22 22:11 AGY01 离线全量与本机 `agy 1.5.14` 隔离动态验证：全量离线单元测试 1055 项（新增 14 项，覆盖 ACP 协议、权限一次性约束、目录越界与 URL 解码、单图、模型读写、中断、崩溃不重放、多 Agent 路由、FIFO 串行、Codex 离线独立运行及同仓库互斥）及 `scripts/check.py`（unittest、compile、dependencies、diff、documents）全部通过；本机 `agy 1.5.14` 隔离临时项目真实运行 `/cd sample-live agy`、`/model list`、`/model set gemini-3.8-flash low`、`/agy status`、多轮文本、单张 PNG 入站、`/stop` 中断与 `/sessions` 全部通过，且实测 `agy --conversation <id>` 互通。未连接真实微信或切换本机生产服务。[施工清单](docs/archive/goals/20261122-2143-antigravity-agent-support.md)。

- 2026-11-18 21:25 原生版本自适应离线全量验证：执行离线单元测试 1041 项（耗时 52.2 秒）0 failure / 0 error，针对性单测验证了 0.170.0 原生握手向前兼容、RPC 特性自适应启用、原生控制/异步追问放行及 WX_CLAWBOT_STRICT_NATIVE_VERSIONS 严格模式阻断；compileall 语法检查通过、git diff --check 无空白违规；scripts/check.py 工程检查（unittest、compile、dependencies、diff、documents）全部通过。仅离线验证，未连接真实原生/微信，未执行 Git 提交或部署。

- 2026-11-18 18:43 静态审计缺陷修复离线全量验证：执行离线单元测试 1036 项（耗时 52.2 秒）0 failure / 0 error，针对性单测验证了图片准备异常隔离、临时文件 0o600 权限加固、并发 dispatch inflight 计数一致性、断连重置未派发图片任务至 received、poll 命令异常隔离、retire 超时吞吐与 drain 等待、occupancy.release_rows 边界防护及 SQLite BEGIN IMMEDIATE 争用隔离；compileall 语法检查通过、git diff --check 无空白违规；scripts/check.py 工程检查（unittest、compile、dependencies、diff、documents）全部通过。仅离线验证，未连接真实原生/微信，未执行 Git 提交或部署。

- 2026-11-17 00:29 0.1.15 发布运行复核：独立核远端双分支／tag 对象及解引用，所有既有 tag 保持；实际 PID／argv／cwd／manifest／安装源码与发布提交、唯一消费者及真实 0.169.0／host ready 通过。13 表完整备份／完整性／外键、旧业务与冻结回执／11 控制记录／12 注册项／2 条历史 unknown、本人当前配置保持；恢复原项目上下文且不恢复输入目标，revision 单调，生产不依赖测试 `.tmp`。无迁移、旧库覆盖、原生输入或额外测试消息。[记录](docs/validation/async-questions-release.md)。

- 2026-11-17 00:09 手机测试清理复核：本人 `/unfocus` 后路由为空，准确 completed／observed／released、完整空队列及最新轮次、launch／PID／启动时间／TTY／cwd／原生身份均核对。仅关闭一个自有终端；独立核进程与终端不存在、其他终端保留、原轮次和空队列保持且未重新加载。桥接不重启、host／native ready、清理前后当前全局配置与桥接配置／凭据保持，产品源码逐文件与已验 manifest 相同。[记录](docs/validation/async-questions-0169.md)。

- 2026-11-16 23:51 微信自由文字闭环：本人两图与准确原生／正式账本证明原问题 options=null、完整问题卡实收、唯一原业务及答案 client、正文摘要一致、observed／completed／released、模型实际采用与最终结果分离。尖括号来自本人答案并原样保留；仅执行一次预定等待命令，无额外测试输入。全局配置较切换基线有差异且来源待确认，清理和整体收尾尚未完成，不把该保护项记作通过。[记录](docs/validation/async-questions-0169.md)。

- 2026-11-16 19:47 异步候选临时加载：本人明确同意后将同一已验 wheel 安装至全新独立目录，准确空闲／正常退出 0／13 表一致性备份后切换，17.895 秒 host／native ready。独立核 PID／argv／cwd／manifest／source、唯一消费者、旧行与冻结回执／11 控制记录／12 注册项／2 历史 unknown 及原选择保持，无迁移、数据恢复覆盖、原生输入或测试微信发送。source c25476ed／wheel e6b1e08da6ee、元数据仍 0.1.14，手机待本人操作，未正式发布。[记录](docs/validation/async-questions-0169.md)。

- 2026-11-16 16:49 异步追问修复：开发树 1028 项／51.920 秒、同一冻结候选 1028 项／51.979 秒及必需检查通过；479 份准确 schema 中异步链路 14 项逐字段核对通过。0.169.0 专用原生双题、唯一补充、切换目标不改投、重复／迟到拒绝及两个自有终端清理通过；独立核原生／SQLite／输入摘要／最终输出／空队列与冻结来源，无真实微信、日常写入或设置变更。手机／加载待授权，整体未验收完成。[记录](docs/validation/async-questions-0169.md)。

- 2026-11-15 07:50 0.1.14 发布运行复核：已提交包文件与冻结 manifest 精确一致，远端双分支及 annotated tag 解引用至 8b84d30；旧 tag 不动。实际 argv／cwd／manifest、managed 来源、非 editable 包及单消费者、host／native ready、账本完整性／外键通过；配置／凭据／全局配置、11 控制记录、12 注册项、2 历史 unknown、旧冻结业务行及原未聚焦上下文保持，无活动占用或待投递。[记录](docs/validation/session-notifications.md)。

- 2026-11-15 07:47 0.1.14 收尾验收：同一冻结制品 977 项／50.256 秒及必需检查、隔离／兼容旧制品保护通过；0.169.0 专用原生、本人微信两条通知截图和四个自有终端清理通过，原未聚焦上下文、旧数据／冻结回执及配置保持。真实 daemon 换代未另行触发；完整源码／制品与公开内容审计无私有值匹配，Git 发布尚在收尾。[记录](docs/validation/session-notifications.md)。
