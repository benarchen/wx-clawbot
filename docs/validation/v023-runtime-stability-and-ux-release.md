# `0.2.3`：Codex 离线连环故障根治、项目管理自动撤销与交互诊断优化归档

- **记录时间**：2026-12-01 23:00（北京时间 `Asia/Shanghai`）
- **版本与存储基线**：`0.2.3` / SQLite `schema 6` / 路由快照 `version 2`
- **治理目标**：根治微信实测暴露的 Codex 离线连环崩溃与 77% CPU 协程泄漏（P0）、历史失效 `launches/*.json` 阻塞 Codex 恢复（P0）、Codex 断连误报 Antigravity 会话（P0）、`/cd` 未就绪误拉空壳 iTerm2 与别名提示不清（P1），实现微信 `/project` 刷新受占用保护自动撤销已删除目录、重构 `/status` 诊断卡片，并对齐 `agy` 卡片短 ID 与首条任务自动标题。

---

## 一、核心改动摘要

1. **根治 Codex 离线连环故障、协程泄漏与历史失效启动记录阻塞（P0）**：
   - `runtime_lifecycle.py`：Codex `connect_native()` 持续失败时不再重建 `offline_controller()`，完整保留已选中的 Antigravity 输入目标、`/sessions` 10 分钟列表与单套 `agy` 执行引擎；`_start_agy_engine()` 改为先停止旧任务，上线切换先构造完整新控制器与 `Execution` 再 `retire()` 旧离线控制器，从根上消除协程泄漏；在线跌回离线时自动调用 `restore_agy_target()` 衔接 Antigravity 聚焦。
   - `controller.py`：`_refresh_contents()` 与 `_query_sessions()` 捕获失效历史 `launches/*.json` 的 `RouteError` 及已删除 `routes.cwd` 的 `(ValueError, OSError)`，根治历史子目录／项目被删后锁死 Codex 连接恢复的死循环。
   - `session_notifications.py`：`begin()`、`tick()`、`recovered()` 严格按 `agent == "codex"` 过滤目标与活动任务，绝不为 Antigravity 会话推送“Codex 连接暂时不可用”。
2. **诊断分类、`/cd` 前置拦截与清晰错误区分（P1）**：
   - `runtime_discovery.py`：新增脱敏错误分类 `RuntimeDiscoveryError(ValueError)` 与 64 步有界迭代 `classify_native_error()`，在不暴露本机路径与原始错误正文前提下向前端输出明确中文诊断与修复提示（如 `daemon_not_running`）。
   - `controller.py` & `routing.py`：`/cd`、`/new`（Codex）在 `native_ready=False` 时前置快速失败，不再白拉 iTerm2 留下空窗或先刷“正在核验；尚未就绪”；`resolve_cd()` 区分“未找到已注册项目”与“目录不可访问”；`select()` 区分“当前无可用会话列表”与“会话列表已过期”。
3. **`/project` 刷新受占用保护自动撤销已删除目录（P1）**：
   - `project_registry.py`、`project_control.py`、`cli.py`：微信 `/project`、`/project list`、`/projects` 在总目录可访问前提下，仅对磁盘确实不存在（`ENOENT`，不含权限异常或坏软链）且通过 `blockers()` 占用校验的项目执行单事务原子撤销（沿用 `version: 1` `operations` 与 `0600` 原配置备份，兼容 `sanitize_routes()`，含去重与长度上限防护；`failed` 态自动降级只读），在列表底部统一输出撤销与跳过说明；项目名改用行内代码便于直接复制。本机 CLI `wx-clawbot project list` 保持默认只读兼容并新增可选 `--prune`。
4. **`/status` 诊断卡片重构与 `agy` 可读性优化（P1/P2）**：
   - `controller.py`、`execution_control.py`、`output.py`：重构 `/status` 分层卡片（版本、默认 Agent、`Codex 运行时` 含未就绪原因、`Antigravity 运行时` 含逻辑会话数、中文去重 `iTerm2 宿主` 消除 `ready (ready)`、基于安全 `config.available()` 的项目健康数、历史已拒绝回执语境说明）。
   - `agents/antigravity.py`、`antigravity_codec.py`、`antigravity_manager.py`：`agy` 卡片短 ID 对齐 `agy --conversation <uuid>` 前 8 位；首条文本任务自动为默认标题生成 24 字脱敏摘要并跨空闲回收保留（不覆盖显式 `/new agy <标题>`）。
5. **契约文档与回归测试**：同步更新 `docs/project-management.md`、`docs/session-notifications.md`、`docs/command-contract-proposal.md` 与 `README.md`；新增 `tests/test_runtime_stability_ux.py`（`T-01`--`T-11` 共 11 项确定性回归测试），覆盖全部修复与 `git diff` 回归审查加固项。

---

## 二、验证结果汇总

### 1. 离线全量门禁（`scripts/check.py`）
- `unittest`：**1092 项**（净增 11 项高风险回归位于 `tests/test_runtime_stability_ux.py`，耗时 54.82 秒，0 失败 / 0 错误 / 0 跳过）
- `compile`（`compileall -q src tests scripts`）：exit 0
- `dependencies`（`pip check`）：exit 0（零新增第三方依赖）
- `diff`（`git diff --check`）：exit 0
- `documents`（JSON、Markdown 本地链接与标题锚点、`pyproject.toml` 与 `__init__.py` 版本一致、`ROADMAP.md` 条数上限）：exit 0

### 2. `0.2.3` 独立非 editable 冻结制品与隔离校验
- 版本：`0.2.3`、`schema: 6`、`editable: false`、`package_files: 68`
- `source_sha256`：`44a328a2ce5c825604feb07d895ae4df4e2b7c29e6eaf17469a1d80e9f2cebfb`
- `wheel_sha256`：`f49a957dfcf3dd66c0f2f3b45cc4b72534e233767250bb9a9779bb1c7b5d0213`
- `lock_sha256`：`0bea01a999e40181a487494415f90ce0ce198a0d6e7df4b99cb0f18ccb78db96`
- 隔离 `-I` 校验：`wx-clawbot --version == 0.2.3`，`wx_clawbot.release verify` 通过，`test_runtime_stability_ux.py`（11/11）+ `test_pre_iteration_remediation.py`（9/9）+ `test_antigravity_acp.py`（9/9）+ `test_antigravity_manager.py`（8/8）+ `test_multi_agent.py`（12/12）共 **49/49** 全部通过。
- 隐私扫描：全量 `git diff` 核查私有绝对路径、token 与凭据形态，0 处泄露。

---

## 三、Git 发布与本机切换结果（2026-12-01 22:55--22:59 北京时间）

- **Git 发布与远端核验**：发布提交 `89a7cd6328d59f2844fc2986c65c743176153a29`（`89a7cd6`）已在 `dev` 提交、`main` 正常快进合并，并在 `main` 创建固定 annotated tag `v0.2.3`（标签对象 `970bb57a789649f3e6623ddd44fe4b248b86f710`，解引用至 `89a7cd6328d59f2844fc2986c65c743176153a29`）；`dev`、`main` 与 `v0.2.3` 原子推送至 `origin` 后经 `git ls-remote` 独立核验一致，`v0.2.2` 等既有 tag 未移动。
- **一致性备份**：正常请求停服并 `launchctl bootout` 确认 `stopped` 且 `consumer_busy: false` 后，通过 SQLite `Connection.backup` 完成 13 表一致性备份至私有 `backups/pre-0.2.3-20261201-2258/`（`schema 6`、`PRAGMA integrity_check=ok`、`foreign_key_check` 0 异常：161 条任务、949 条 Outbox、77 条已释放占用、515 条 Inbox、942 条投递尝试、14 条交互、2 条异步追问），同步备份私有 `config.json`、`credentials.json`、`managed.json`、11 份 `native-controls/` 记录与原 `local.wx-clawbot.plist`（目录 `0700` / 文件 `0600`）。
- **正式制品切换与独立核验**：使用同一已验冻结包目录 `0.2.3-f49a957dfcf3` 原子更新 `local.wx-clawbot.plist` 并经 `plutil -lint` 校验后 `launchctl bootstrap`；**1.280 秒**恢复运行并连通本机 Codex `0.172.0` daemon（PID `20096`、`cli --version == 0.2.3`、`managed.json` 源码摘要 `44a328a2ce5c...` 与冻结 manifest 精确一致），复核 `host: ready`、`native: ready`、`antigravity: standby`（0 个存活 `agy acp --stdio` 进程）、CPU `0.5%` / RSS `76 MB`；12 项注册项目、11 份控制意图记录、161 条任务（含 2 条历史 `unknown` 未重放）、949 条 Outbox（938 accepted / 3 rejected / 8 superseded）与 77 条占用全部完整保持。
- **验证限制**：本次未连接真实微信发送测试消息，亦未修改 `wx-clawbot` 以外的全局配置；Codex `0.172.0` 图片输入白名单保持保守策略未放开，待后续专项核验。
