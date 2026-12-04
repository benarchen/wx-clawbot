# `0.2.5`：微信命令精简与 `/project` 总目录自动双向同步发布与本机切换归档

- **记录时间**：2026-12-05 00:38（北京时间 `Asia/Shanghai`）
- **版本与存储基线**：`0.2.5` / SQLite `schema 6` / 路由快照 `version 2`
- **治理目标**：将微信端命令集由 21 个主命令精简为 13 个主命令（保留 `/ss`、`/f`、`/uf` 3 个高频短别名），收敛重复的后端状态与控制入口，彻底移除 `/attach`、`/detach` 与 `/send`；同时为 `/project` 增加显式刷新总目录第一层自动双向同步能力（新增自动注册、已删受占用保护自动撤销、底部汇总提示，CLI 保持默认只读并新增 `--sync`）。

---

## 一、核心改动摘要

1. **微信端命令精简与迁移指引（`commands.py`、`controller.py`、`native_controls.py`、`agents/registry.py`、`execution_control.py`、`service.py`）**：
   - 保留 13 个主命令（`/project`、`/cd`、`/new`、`/sessions`、`/focus <序号|off>`、`/status`、`/stop`、`/approve`、`/deny`、`/answer`、`/model`、`/agent`、`/help`）及 3 个短别名（`/ss`、`/f`、`/uf`）。
   - `/codex status`、`/agy status`、`/agent status` 合并为 `/agent`；`/agy restart` 并入 `/agent restart`；`/fast [on|off]` 并入 `/model fast [on|off]`；`/unfocus` 并入 `/focus off`（保留 `/uf`）；`/help` 重排为 4 组短卡并隐藏 `/project add/remove`。
   - 彻底移除 `/attach`（`/a`）、`/detach`（`/ua`）与 `/send`（`/s`），从 `/status` 总览移除「观察会话」行；微信端移除 `/projects` 与 `/project check`（检查留在本机 CLI）；输入已合并／迁移旧命令返回明确的新命令指引。
   - 底层保持 SQLite `schema 6` 与路由快照 `version 2` 兼容，重启恢复或宿主恢复加载历史快照时自动丢弃残留 `observer` 字段而不影响有效输入目标。
2. **`/project` 总目录自动双向同步（`project_registry.py`、`project_control.py`、`runtime_lifecycle.py`、`cli.py`）**：
   - 微信显式发送 `/project` 且 `workspace_root` 健康可访问时，在单次原子事务内同步第一层直接子目录（启动／重连仍不扫描）：自动注册新增合法子目录并受 `blockers` 保护撤销已删除旧项，底部统一提示自动注册、自动撤销、因占用暂未撤销与未自动注册原因；无变动时不写磁盘也不附额外提示。
   - 安全边界严格在 `lstat` 前跳过 `openclaw-local`（含大小写变体）与点开头隐藏项，过滤普通文件与外跳／坏软链；目录名不合法、别名冲突或超出 256 项注册上限时跳过并提示，不中断查询；总目录超过 1024 目录项或不可访问时保守降级。
   - 本机 CLI `wx-clawbot project list` 保持默认只读 JSON 与 `--prune` 兼容，新增 `--sync` 对齐双向同步（支持离线停服与在线 IPC 双路径）。
3. **契约与回归测试**：同步 `AGENTS.md`、`README.md`、`docs/command-contract-proposal.md`、`docs/project-management.md`、`docs/native-controls.md`、`docs/development-contracts.md`、`docs/image-input.md`；新增 `tests/test_project_sync.py` 并更新 15 份回归测试。

---

## 二、验证结果汇总

### 1. 离线全量门禁（`scripts/check.py`）
- `unittest`：**1102 项**（含新增 `test_project_sync.py` 及命令迁移／渲染回归，耗时 55.84 秒，0 失败 / 0 错误 / 0 跳过）
- `compile`、`dependencies`、`diff`、`documents`：全部 `exit 0`；隐私自检 0 命中。

### 2. `0.2.5` 独立非 editable 冻结制品与隔离校验
- 版本：`0.2.5`、`schema: 6`、`editable: false`、`package_files: 68`
- `source_sha256`：`cf6c9bb045fde186ca4cf743d6c3a6c7b926324a8e880561500150279f2c893e`
- `wheel_sha256`：`ed743495eefda869299c9f5acd0bb1a2c306c261bd2c62671c8d19bb783e36fa`
- `lock_sha256`：`0bea01a999e40181a487494415f90ce0ce198a0d6e7df4b99cb0f18ccb78db96`
- 隔离 `-I` 校验：`wx-clawbot --version == 0.2.5`，`wx_clawbot.release verify` 通过，非 editable `site-packages` 隔离核心复测 **168/168**（`test_commands`、`test_command_display`、`test_project_*`、`test_native_control*`、`test_runtime_stability_ux`、`test_multi_agent`、`test_antigravity_manager`，耗时 6.67 秒，0 跳过）全部通过。

---

## 三、Git 发布与本机切换结果（2026-12-05 00:35--00:38 北京时间）

- **Git 发布与远端核验**：发布提交 `9b9ba2081ac7d68b6823b8b40aeb1594a2b9fe5f`（`9b9ba20`）已在 `dev` 提交、`main` 正常快进合并，并在 `main` 创建固定 annotated tag `v0.2.5`（标签对象 `a8d66cc87258a0dce3e4e3e7afe50e3727ff4ddb`，解引用至 `9b9ba2081ac7d68b6823b8b40aeb1594a2b9fe5f`）；`dev`、`main` 与 `v0.2.5` 原子推送至 `origin` 后经 `git ls-remote` 独立核验一致，`v0.2.4` 等既有 tag 未移动。
- **一致性备份**：正常请求停服（旧 `0.2.4` 进程 PID `85242` 退出码 `0`）并 `launchctl bootout` 确认 `stopped` 且 `consumer_busy: false` 后，通过 SQLite `Connection.backup` 完成 13 表一致性备份至私有 `backups/pre-0.2.5-20261205-0037/`（`schema 6`、`PRAGMA integrity_check=ok`、`foreign_key_check` 0 异常：170 条任务、987 条 Outbox、86 条已释放占用、536 条 Inbox、980 条投递尝试、14 条交互、2 条异步追问），同步备份私有 `config.json`、`credentials.json`、`managed.json`、11 份 `native-controls/` 记录与原 `local.wx-clawbot.plist`（目录 `0700` / 文件 `0600`）。
- **正式制品切换与独立核验**：使用同一已验冻结包目录 `0.2.5-ed743495eefd` 原子更新 `local.wx-clawbot.plist`（含 `ProgramArguments`、`WX_CLAWBOT_RELEASE_MANIFEST` 与 `WorkingDirectory`）并经 `plutil -lint` 校验后 `launchctl bootstrap`；**0.967 秒**启动恢复（PID `45655`、`cwd` 精确指向 `releases/0.2.5-ed743495eefd`、`cli --version == 0.2.5`、`managed.json` 源码摘要 `cf6c9bb045fd...` 与冻结 manifest 精确一致），稳定处于 `antigravity: standby`（0 个存活 `agy acp --stdio` 进程；切换期间未启动或触碰本机当前未运行的 iTerm2 与 Codex daemon）；在线只读 IPC `project list` 返回 `ok`（9 项注册项、revision 4 未改写），11 份控制记录、170 条任务（2 条历史 `unknown` 未重放）、987 条 Outbox 与 86 条占用全部完整保持。
- **验证限制**：本次未通过自动化向微信发送消息，实际微信端 `/help`、`/project` 自动同步及精简命令体验留待本人直接在手机微信使用核验。
