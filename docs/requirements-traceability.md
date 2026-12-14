# 需求、实现、测试与证据追溯

适用应用 0.2.2。P01 至 P14 的需求与验收以 [PRD](product-design.md#8-首版验收)为准，V00 至 V08 以[开发契约](development-contracts.md#9-关键接口验证关卡)为准。本表定位实现与已有证据，不宣称所有历史关卡在本轮或每个原生版本重新执行；当前进度只见 [ROADMAP](../ROADMAP.md)，逐能力版本和手机范围见[协议矩阵](protocol-baseline.md)。

## 核心产品需求

PRJ01 是 P02／P03 的已验收扩展，离线、专用原生与本人手机闭环已完成，随 0.1.11 发布：一层初始化与双端注册→[项目管理契约](project-management.md)→`config.py`／`project_registry.py`／`project_control.py`／运行生命周期→[文件与配置测试](../tests/test_project_registry.py)／[真实本地 IPC 与竞争测试](../tests/test_project_runtime.py)→[专用原生及阶段证据](validation/project-management.md)。原 P／V 编号不改，不能把原 W05 的通过用于宣称新项目管理已全部验收。

测试列中的方法均来自现有源码，可在对应文件搜索；列举代表性失败路径，其他回归按测试指南选择。所有证据按其当时版本和前置解读，TGT02 的无读屏语义取代旧身份要求，但不倒改旧实测。

| 需求 | 命令／旅程与技术设计 | 实现入口 | 现有离线测试及关键断言 | 动态／手机证据与范围 |
| --- | --- | --- | --- | --- |
| P01 本人收发 | 首次绑定；[微信协议](wechat-protocol.md)；V06 | [login](../src/wx_clawbot/channels/login.py)、[messages](../src/wx_clawbot/channels/messages.py)、[state](../src/wx_clawbot/channels/state.py) | [wechat_login](../tests/test_wechat_login.py)：unconfirmed_owner；[wechat_state](../tests/test_wechat_state.py)：unknown_identity、cursor_and_inbox_rollback | [W04](validation/w04.md)：本人扫码／绑定／往返，不证明固定自然过期时间 |
| P02 多项目 | `/cd` 与返回；[架构第 5 节](architecture-design.md#5-项目目录与上下文)；V02／V05 | [config](../src/wx_clawbot/config.py)、[routing](../src/wx_clawbot/routing.py)、[controller](../src/wx_clawbot/controller.py) | [routing](../tests/test_routing.py)、[controller](../tests/test_controller.py)、[independent_target](../tests/test_independent_target.py)：cd_reuses_managed_a | [W05](validation/w05.md)临时项目、[W08](validation/w08.md)获授权真实项目；规则责任按 AUD01，非逐轮重载 |
| P03 目录边界 | `/cd` 真实解析；V05 | [config](../src/wx_clawbot/config.py)、[routing](../src/wx_clawbot/routing.py) | [config](../tests/test_config.py)、[routing](../tests/test_routing.py)、[visible_launch](../tests/test_visible_launch.py)：registered_path_replaced_with_symlink | W05 特殊路径／注入；不是操作系统权限隔离证明 |
| P04 发现／单发 | `/sessions`、`/send`；[身份](native-session-identity.md)；V01／V02 | [catalog](../src/wx_clawbot/catalog.py)、[sessions](../src/wx_clawbot/sessions.py)、controller | [native_identity](../tests/test_native_identity.py)：fork_shared_native_session_root、not_loaded；[native_target_lifecycle](../tests/test_native_target_lifecycle.py)：all_native_operations_trap_screen_identity_reads | [W02](validation/w02.md)原多轮；[TGT02](validation/native-session-no-footer.md)无 ID 首次接入，后台不对应当前窗口 |
| P05 聚焦／退出 | `/focus`、`/unfocus`、`/sessions`；[命令](command-contract-proposal.md) | routing、controller、[subscriptions](../src/wx_clawbot/subscriptions.py) | [independent_target](../tests/test_independent_target.py)：desktop_switch_preserves_focus、unloaded_original；[routing](../tests/test_routing.py)列表保留目标；[controller](../tests/test_controller.py)纯查询／订阅／失败／并发回归 | [TGT01](validation/wechat-independent-target.md)、TGT02：A／B 切换及卸载拒绝；查询边界的新验证见 ROADMAP，旧记录保留当时语义 |
| P06 可见新建 | `/cd`／`/new`；架构 F05；V05 | [visible](../src/wx_clawbot/hosts/visible.py)、[launcher](../src/wx_clawbot/launcher.py)、controller | [visible_launch](../tests/test_visible_launch.py)：lost_host_ack、duplicate_nonce、ready_requires_actual_boot_provenance_and_unique_completed_native_handshake | W05、[冷启动](validation/iterm-cold-start-live.md)、TGT02；新窗口不代表 ready，失败意图不重复 |
| P07 实际工作 | 场景 A／B；原生队列；V02 | [execution](../src/wx_clawbot/execution.py)、[queue](../src/wx_clawbot/agents/queue.py) | [controller](../tests/test_controller.py)、[native_queue](../tests/test_native_queue.py)关联、结果和错误 | [W08](validation/w08.md)临时项目文件／测试及真实项目只读关卡；不授予后续项目写权限 |
| P08 同步决定 | `/approve`／`/deny`／`/answer r-...`；V03 | [interactions](../src/wx_clawbot/interactions.py)、execution | [interactions](../tests/test_interactions.py)、[interaction_acceptance](../tests/test_interaction_acceptance.py)、[recovery_state](../tests/test_recovery_state.py)：uncertain_answer_cannot_be_reopened | [W03](validation/w03.md)、W08、[HOST01](validation/host-lifecycle-recovery.md)各同步场景；跨端首答不延伸至异步 |
| P09 队列／取消 | 微信／桌面专用队列、`/stop`；V04 | queue、execution、[admission](../src/wx_clawbot/admission.py) | [native_queue](../tests/test_native_queue.py)：unknown_add_outcome、cancel_requires_matching、wrong_active_turn；[engineering_boundaries](../tests/test_engineering_boundaries.py)：released_unknown 不混入候选 | W03 专用队列／TUI 反例；W08、HOST01 原生中断；不保证杀全部子进程或自动解除暂停 |
| P10 重复／故障 | 冻结目标、unknown 不重放；V07 | runtime_state、execution、[delivery](../src/wx_clawbot/delivery.py) | [wechat_state](../tests/test_wechat_state.py)、[recovery_state](../tests/test_recovery_state.py)、[delivery_state](../tests/test_delivery_state.py) | [W06](validation/w06.md)、REC01、ENG01 各故障点；API accepted 不是手机已读 |
| P11 长结果 | 架构 F04；[排版](wechat-markdown.md)；V08 | [output](../src/wx_clawbot/output.py)、[results](../src/wx_clawbot/results.py)、delivery | [markdown_rendering](../tests/test_markdown_rendering.py)、[markdown_delivery](../tests/test_markdown_delivery.py)、[render_worker](../tests/test_render_worker.py)保真／冻结／回收 | [MD01](validation/wechat-markdown.md)：Android 显示和实际复制；Mac 缺陷保留，不能补为全兼容 |
| P12 保护边界 | [安全](../SECURITY.md)、[规则](project-rules.md)；V00／V05／V07 | [private](../src/wx_clawbot/channels/private.py)、[http](../src/wx_clawbot/channels/http.py)、release 等 | [wechat_http](../tests/test_wechat_http.py)、[image_media](../tests/test_image_media.py)、[release](../tests/test_release.py)、[rules_native](../tests/test_rules_native.py) | W02／W05 单次授权历史，AUD01 规则反例、各发布隐私核对；不是全面安全审计 |
| P13 重启恢复 | 状态、依赖生命周期；V07 | [runtime_lifecycle](../src/wx_clawbot/runtime_lifecycle.py)、[operations](../src/wx_clawbot/operations.py)、controller.restore | [runtime_lifecycle](../tests/test_runtime_lifecycle.py)、[native_target_lifecycle](../tests/test_native_target_lifecycle.py)：v2_restore、runtime_or_native_session_change | HOST01、TGT02 同代次重启／宿主缺席及卸载拒绝；历史结果恢复不授予路由 |
| P14 扩展边界 | 能力声明／unsupported 与双后端对称治理；[适配契约](development-contracts.md#3-规范化对象与接口) | [agents/base](../src/wx_clawbot/agents/base.py)、[agents/registry](../src/wx_clawbot/agents/registry.py)、controller、subscriptions | [controller](../tests/test_controller.py)、[subscriptions](../tests/test_subscriptions.py)、[multi_agent](../tests/test_multi_agent.py) | 首版替身验证边界；0.2.0 起正式接入第二真实后端 Antigravity（`agy acp`）并完成对称治理与真机自测，仍不宣称通用无代码插件系统 |

## 后续纳入的能力与质量要求

P05／P13 会话通知变更：[产品与技术专题](session-notifications.md) → controller／sessions 的原因分类、session_notifications 的角色及连接 episode、runtime_state 的原子 Outbox → [通知测试](../tests/test_session_notifications.py)及 runtime_lifecycle／controller 回归。开发实现、离线、真实原生、手机及部署分列于 ROADMAP；既有 HOST01／TGT02 历史证据不扩写为本次新通知已验收。

| 主题 | 产品行为／设计 | 实现／现有测试 | 证据与未覆盖边界 |
| --- | --- | --- | --- |
| IMG01 | 单静态图、固定目标、FIFO、准备与执行分离；[指南](image-input.md) | [images](../src/wx_clawbot/images.py)、[media](../src/wx_clawbot/channels/media.py)、image_controller／image_media／image_schema 测试 | IMG01／HOST01 真机；同消息图文和新版手机专项不能由解析测试补足 |
| HOST01 | 通道独立、按需宿主、代次／授权截止 | hosts/lifecycle、runtime_lifecycle；host_connection／host_lifecycle 测试 | HOST01；冷启动后由 0.167.0 专用复测补证，不等于每次新建无限成功 |
| REC01 | 结果／占用分离、等待／处置 | [admission_recovery](../src/wx_clawbot/admission_recovery.py)、occupancy；[对应测试](../tests/test_admission_recovery.py)：merged_terminal_history、busy_idle_alone、late_native_activity | [REC01](validation/admission-recovery.md)；无超时自动解锁或 force |
| ASK01 | 原轮次补充、单次意图、竞争提示；入口拒绝与任务状态分开，追问不混入最终答案 | [async_questions](../src/wx_clawbot/async_questions.py)、async_state／output；[原回归](../tests/test_async_questions.py)：foreign_after_accepted、expiry_599_valid_and_600_invalid；[0.169.0 回归](../tests/test_async_question_0169.py)：分类通知、修订失效、结果分离及原异步保护 | [ASK01](validation/async-questions.md)为原 0.166.0 原生＋真人；[新专项](validation/async-questions-0169.md)区分 0.169.0 候选原生、手机与部署，不继承旧版手机通过 |
| ENG01 | 运行隔离、CPU 资源、容量和控制响应 | release／render_worker／managed；release、engineering_boundaries／async_model、performance 测试 | [ENG01](validation/engineering-hardening.md)合成负载／真实原生／切换分列；本地基准非 SLA |
| TGT01／TGT02 | 微信独立选择、无页脚首次接入、准确 v1／v2 兼容 | sessions／catalog／controller；independent_target／native_identity／native_target_lifecycle／visible_launch | 对应功能证据及[0.1.8 发布](validation/native-session-release.md)；没有移动 ID 到标题或修改官方 CLI |
| 原生规则 | 不保证热刷新、检测或自动阻断 | sessions／execution；rules_native 及真实实验入口 | [AUD01](validation/native-diagnostics-rules.md)的 0.166.0 实验与本人接受契约；不推广为所有版本内部缓存事实 |
| 微信上下文 | 不猜 TTL、未知投递保护 | channels／delivery；context_observation／context_recheck 测试 | W04、W08 已记录观察和确定性故障；自然失效触发仍未验证 |
| AUD02（0.1.16） | 静态审计缺陷修复、0o600 权限加固、`execution_control` 拆分与事务统一 | `execution.py`、`execution_control.py`、`runtime_state.py`、`channels/private.py`、`service.py`；[test_audit_remediation](../tests/test_audit_remediation.py) | [AUD02 清单](archive/goals/20261118-1823-audit-remediation.md)、[0.1.16 发布](validation/audit-remediation-release.md) |
| 版本自适应（0.1.17） | Codex `[0.169.0, 0.300.0)` SemVer 向前自适应与严格模式开关 | `agents/codex.py`、`native_controls.py`、`async_questions.py`；[test_codex_connection](../tests/test_codex_connection.py) | [0.1.17 发布](validation/codex-forward-compatibility-release.md)；0.2.6 单图从 `0.177.4` 起按[独立基线](validation/codex-01774-image.md)向前兼容 |
| AGY01／V020（0.2.0） | 多 Agent 架构、Antigravity `agy acp`、单图、`ControlJournal` 与 `admission-release` 对称治理 | `agents/antigravity*.py`、`agents/acp_rpc.py`、`agents/registry.py`、`admission_ops.py`；[test_antigravity_acp](../tests/test_antigravity_acp.py)、[test_multi_agent](../tests/test_multi_agent.py) | [V020 清单](archive/goals/20261123-2225-v020-multi-agent-hardening-and-release.md)、[0.2.0 发布](validation/v020-multi-agent-release.md)（`agy 1.5.14` 隔离 9 步自测） |
| 零常驻待机（0.2.1） | `agy acp` 启动零进程 `standby`、单飞唤醒、5 分钟空闲回收、40 分钟安全轮换与 `/agy restart` | `agents/antigravity_manager.py`、`runtime_lifecycle.py`、`native_controls.py`；[test_antigravity_manager](../tests/test_antigravity_manager.py)、[test_pre_iteration_remediation](../tests/test_pre_iteration_remediation.py) | [0.2.1 发布](validation/v021-agy-lifecycle-release.md)（`agy 1.5.20` 隔离 7 步自测，杜绝 Keychain 账号覆写） |

## 使用与维护

增加／改变核心行为时更新对应需求、命令、设计、模块、测试及适用证据；没有真实证据就保留缺口，不用测试名称填作已通过。测试文件链接只保证可定位，验证执行结果须另记录。当前表按 DOC01 从源码与历史记录逐项核对；本轮未重新执行功能、原生或手机测试。

## NCM01 开发阶段

标题保留既有链接；本阶段成果纳入 0.1.12，Git 交付见[发布记录](validation/native-controls-release.md)，既有原生／手机证据不因版本更名扩写。

0.1.13 仅补正可见启动的制品环境固定，不改变产品能力、协议兼容或数据格式；新增回归与真实复测见[启动修复记录](validation/visible-launch-manifest.md)。

[施工清单](archive/goals/20261109-2349-native-control-commands.md) C01 至 C08 → [原生命令契约](native-controls.md) → `commands.py`／`controller.py`／`native_controls.py`／`agents/codex.py`／`execution.py` → [查询与语法测试](../tests/test_native_controls.py)、连接／控制器测试及[授权专用探针](../tests/integration/native_controls_probe.py) → [阶段证据](validation/native-controls.md)。查询阶段的离线通过不能代替设置写入、竞争、原生与手机关卡，原 P／V 编号保持。

`test_native_control_writes.py`／`test_control_journal.py`／`test_native_control_process.py` 覆盖联合字段、Fast、忙碌、事件、磁盘和隔离进程崩溃；Controller 覆盖接收预留／派发锁及活跃交互。T20／T23 的原生竞争及 Fast 证明范围按本人接受边界验收，不承诺桌面原子保护。T24 即时 TUI 旧显示与实际新值差异保留；桌面手动后续采用已有准确 turn_context，不能扩写为即时 UI 刷新保证。

0.169.0 冻结功能候选 924 项及专用原生通过，T33 至 T36 的本人手机统一命令、账号额度、桌面／busy、原设置／B／配置保护与自有终端清理均已核对。旧单字段结果仍限原候选；最终设置与三个测试输入有准确身份／事件／turn 证据，详见 [0.169.0 记录](validation/codex-0169.md)。

C07／T26 至 T28：同版 schema、实际只读接口和本人手机均证明账号两窗口额度；token 事件缓存仍有准确范围和边界校验，默认隐藏其诊断明细。新增[展示测试](../tests/test_command_display.py)覆盖窄屏独立段落、原始字段隐藏、中文状态／未知值、目录默认和操作编号保留；最终去重制品同包 932 项／47.553 秒及必需检查通过。360 px 预览、本人会话／任务实收与最后四图的去重 status／8 项模型目录／完整 help 均已核验；实际加载／旧数据保护通过，逐 T／A／D 索引及 G09／G10 结果见[验收记录](validation/native-controls.md)。

设置读取生命周期后续：`read_settings` → 双版本卸载拒绝及归档拒绝回归 → [0.169.0 专用原生证据](validation/native-settings-lifecycle.md)。保留真实关闭／归档／交错请求与独立卸载核验范围，不将合成接受 resume 的模型扩写为已确认线上故障。
