# `0.2.2`：新功能迭代前体检整改、Antigravity 生命周期加固与全量文档对齐归档

- **记录时间**：2026-12-01 07:49（北京时间 `Asia/Shanghai`）
- **版本与存储基线**：`0.2.2` / SQLite `schema 6` / 路由快照 `version 2`
- **治理目标**：在开启下一轮功能迭代前完成全面只读体检与系统性整改，根治 `0.2.1` 零常驻回收后的跨子进程审批崩溃（P0）及 7 项生命周期／异常处理 P1、5 项 P2／精简项，按最新全局规范重构 `AGENTS.md`，并将全部 23 份现行文档及 F02／F03 派生架构图对齐至最新多 Agent 源码真源。

---

## 一、核心改动摘要

1. **P0 根治（跨子进程审批与 SQLite 唯一代次隔离）**：`execution.py` 在注册 `ACP_APPROVAL` 时检查缓存 `InteractionBroker` 的连通性与 `rpc` 实例，失配或断连即重建并分配独立连接代次（`f"{self.generation}:agy:{uuid}"`），同步更新 `persist_interaction()` 与 `Execution.run()` 退出清理，根治 `agy` 空闲回收／`/agy restart`／崩溃恢复后请求 ID 复用到 `1` 时触发内存 `ValueError` 或 SQLite `UNIQUE(generation, native_key)` 击溃执行引擎的问题。
2. **7 项 P1 加固**：修复 `AntigravityManager._lease()` 与 `recycle()` 遇死连接误用 `expected=True` 吞掉异常断连回调；新增不触发冷启的轻量租约 `_lease_existing()` 保护 `observe_loaded`、`cancel_turn`、`evict_idle_sessions`；断连时持久化将 `ACP_APPROVAL` 标为 `stale` 并 supersede `-prompt*` 队列，恢复 `standby` 后自动重建聚焦会话的 `catalog.sessions`；`complete_agy` 与 `StdioJsonRpc` 截断超长输出／错误避免 `task_finish` 越界；`service.poll()` 向上传播 `RouteCommitFailed`／`ProtocolError`／`sqlite3.Error`；为纯 `agy` 模式 `_agy_engine_tasks` 增加监督重启与致命错误传播；`set_model_and_effort` 前置拒绝无思考等级模型、第二步失败记 `unknown` 并加 `session.lock`。
3. **5 项 P2 与复用精简**：拆分 `launch_blockers` 走 `to_thread` 消除重复 SQLite 打开并统一 `0o600` 备份；模块级缓存 `libproc` 并异步调用；`managed.py` 信号日志移出信号处理器；修复早到 `ACP_APPROVAL` 状态更新与 CLI 无效 `--agy-executable`／`doctor` 重复探测；`acp_rpc._read_stderr` 改有界分块读防超长行；重复 `_thread_dict`／`resolve_model_request` 下沉 `antigravity_codec.py`，清理 3 处孤立导入，`/help` 分组标题更名为 `**Agent 控制命令**`。
4. **规范、文档与架构图全量同步**：按最新全局规范重构 `AGENTS.md`（122 行）；修复 6 份 P0 文档（`development-contracts.md`、`command-contract-proposal.md`、`protocol-baseline.md`、`operations.md`、`product-design.md`、`native-controls.md`）事实错误与断表；对齐 10 份 P1 文档并收拢 `ROADMAP.md` 历史段落至 `docs/validation/local-release.md`；用 Mermaid CLI `12.2.0` 重渲染 `architecture-F02.svg`（源 SHA256 `32646cc44130`）与 `architecture-F03.svg`（源 SHA256 `3457562b4909`）并完成 XML 与 PNG 视觉核查。

---

## 二、验证结果汇总

### 1. 离线全量门禁（`scripts/check.py`）
- `unittest`：**1081 项**（净增 9 项高风险回归位于 `tests/test_pre_iteration_remediation.py`，耗时 61.15 秒，0 失败 / 0 错误 / 0 跳过）
- `compile`（`compileall -q src tests scripts`）：exit 0
- `dependencies`（`pip check`）：exit 0（零新增第三方依赖）
- `diff`（`git diff --check`）：exit 0
- `documents`（JSON、Markdown 本地链接与标题锚点、`pyproject.toml` 与 `__init__.py` 版本一致、`ROADMAP.md` 条数上限）：exit 0

### 2. `0.2.2` 独立非 editable 冻结制品与隔离校验
- 版本：`0.2.2`、`schema: 6`、`editable: false`、`package_files: 68`
- `source_sha256`：`ea5b2077976f6e0377dae85bb2c324cfd9a39421b16970fc4fac49b9c137555d`
- `wheel_sha256`：`4e1682eedabc2d4b04578d89b19a5a19a30d48e70bc0663542d2bd8946303020`
- `lock_sha256`：`0bea01a999e40181a487494415f90ce0ce198a0d6e7df4b99cb0f18ccb78db96`
- 隔离 `-I` 校验：`wx-clawbot --version == 0.2.2`，`wx_clawbot.release verify` 通过，`test_pre_iteration_remediation.py`（9/9）+ `test_antigravity_acp.py`（9/9）+ `test_antigravity_manager.py`（8/8）+ `test_multi_agent.py`（12/12）共 **38/38** 全部通过。
- 隐私扫描：全量 `git diff` 核查私有绝对路径、token 与凭据形态，0 处泄露。

---

## 三、Git 发布与本机切换结果（2026-12-01 07:47--07:49 北京时间）

- **Git 发布与远端核验**：发布提交 `944e746fe015d0e078254d5480ef6d16bb7b9538`（`944e746`）已在 `dev` 提交、`main` 正常快进合并，并在 `main` 创建固定 annotated tag `v0.2.2`（标签对象 `67a4952a43feb1131c2b1d5af2512c6f5b0f06b0`，解引用至 `944e746fe015d0e078254d5480ef6d16bb7b9538`）；`dev`、`main` 与 `v0.2.2` 原子推送至 `origin` 后经 `git ls-remote` 独立核验一致，`v0.2.1` 等既有 tag 未移动。
- **一致性备份**：正常请求停服并 `launchctl bootout` 确认 `stopped` 且 `consumer_busy: false` 后，通过 SQLite `Connection.backup` 完成 13 表一致性备份至私有 `backups/pre-0.2.2-20261201-0747/`（`schema 6`、`PRAGMA integrity_check=ok`、`foreign_key_check` 0 异常：161 条任务、901 条 Outbox、77 条已释放占用、476 条 Inbox、894 条投递尝试），同步备份私有 `config.json`、`credentials.json`、`managed.json`、11 份 `native-controls/` 记录与原 `local.wx-clawbot.plist`（目录 `0700` / 文件 `0600`）。
- **正式制品切换与独立核验**：使用同一已验冻结包目录 `0.2.2-4e1682eedabc` 原子更新 `local.wx-clawbot.plist` 并经 `plutil -lint` 校验后 `launchctl bootstrap`；**0.299 秒**恢复运行（PID `49962`、`cli --version == 0.2.2`、`managed.json` 源码摘要 `ea5b2077976f...` 与冻结 manifest 精确一致），`antigravity` 处于 **`standby`**，实查 `pgrep -fl "agy acp --stdio"` 为 **0 进程**；12 项注册项目、11 份控制意图记录、161 条任务（含 2 条历史 `unknown` 未重放）、901 条 Outbox 与 77 条占用全部完整保持。
- **验证限制**：本次未连接真实微信发送测试消息，亦未重启用户 Codex／iTerm2 或修改全局设置。
