# `0.2.1`：Antigravity（`agy acp --stdio`）按需待机与空闲回收验证与发布归档

- **记录时间**：2026-11-30 00:23（北京时间 `Asia/Shanghai`）
- **版本与存储基线**：`0.2.1` / SQLite `schema 6` / 路由快照 `version 2`
- **问题根因与治理目标**：`agy` 官方客户端仅在进程启动时读取一次 macOS Keychain，随后约每 55 分钟自动刷新 OAuth token 并直接写回 Keychain。`0.2.0` 中 `wx_clawbot` 随服务常驻 `agy acp --stdio` 导致用户在终端登出切号后被后台旧子进程静默覆写回旧账号。本次通过「增强版方案 C」收敛在 `agents/antigravity_manager.py` 进程管理层根治该问题。

---

## 一、 核心实现摘要

1. **零常驻启动待机（`standby`）**：新增 `src/wx_clawbot/agents/antigravity_manager.py`，服务启动与路由恢复（`register_restored_session()`）均保持 0 个 `agy acp --stdio` 子进程，`/sessions` 纯查询读取逻辑活跃会话表不唤醒进程。
2. **并发单飞拉起（Singleflight）与租约保护**：`_lifecycle_lock` + `_active_ops` 租约保证并发请求至多拉起 1 个子进程，且释放锁前已登记租约，杜绝唤醒瞬间被回收器误杀；`Execution.dispatch()` 在标记 `attempted = True` 前先调用 `prepare_session()`，确保冷启或 `session/resume` 失败干净标记 `failed` 而非误锁 `unknown`。
3. **短空闲自动回收 + 软最长存活安全间隙轮换**：默认 `idle_ttl = 300s`（5 分钟，`WX_CLAWBOT_AGY_IDLE_TTL` 可调）与 `max_lifetime = 2400s`（40 分钟，`WX_CLAWBOT_AGY_MAX_LIFETIME` 可调）。仅在 `_active_ops == 0`、无活跃 turn、事件队列为空、无待处理 `ACP_APPROVAL` 且无活跃／排队／预留任务时平滑回收至 `standby`；连续对话满 40 分钟在下一轮操作前安全间隙自动轮换，绝不中途打断活跃会话。
4. **显式 `/agy restart` 与状态可观测性**：支持任意聚焦状态下发送 `/agy restart` 在空闲时立即回收子进程回到 `standby`（忙碌时明确拒绝）；`managed.py` 与 `operations.py` 状态白名单纳入 `standby`，微信 `/status` 与 `/agy status` 区分展示待机（0 进程）与运行中已存活时长。

---

## 二、 验证结果汇总

### 1. 离线全量门禁（`scripts/check.py`）
- `unittest`：**1072 项**（净增 8 项专项测试，0 失败 / 0 错误 / 0 跳过）
- `compile`（`compileall -q src tests scripts`）：exit 0
- `dependencies`（`pip check`）：exit 0（零新增第三方依赖）
- `diff`（`git diff --check`）：exit 0
- `documents`（JSON、Markdown 相对链接与标题锚点、`pyproject.toml` 与 `__init__.py` 版本一致、`ROADMAP.md` 条数上限）：exit 0

### 2. 本机 `agy 1.5.20` 隔离真机自测（`.tmp/v021-live-verify/`，已清理）
- `1_standby_zero_proc`：启动即 `standby`，0 个 `agy acp --stdio` 进程。
- `2_wake_and_create`：首次按需拉起真实 `agy 1.5.20`（`session/new`）耗时 **3.153 秒**，状态切换 `ready`。
- `3_round1_and_model_set`：写入唯一验证码记忆并执行 `/model set gemini-3.8-flash low` 确认生效。
- `4_idle_recycle`：空闲超 `idle_ttl` 后 `maintain()` 返回 `idle_ttl`，旧子进程真实退出（`os.kill(pid1, 0)` 不存在），进入 `standby`。
- `5_standby_list_no_wake`：`standby` 下 `list_active_sessions()` 保留逻辑会话且不拉起子进程。
- `6_resume_and_memory`：二次唤醒耗时 **2.582 秒**（新 PID != 旧 PID），`session/resume` 准确回忆上一轮验证码，上下文记忆 **100% 无损延续**；同时实测确认 `agy 1.5.20` 服务端不跨子进程持久化临时 `/model set` 覆盖（重启后回到当前登录账号默认模型 `gemini-4-neon / high`），已在文档与 `/agy restart` 回执中如实说明边界。
- `7_manual_recycle`：显式 `recycle(reason="manual_restart")` 使新子进程真实退出回到 `standby`，再次调用幂等返回 `recycled: false`。

---

## 三、 冻结制品、Git 发布与本机部署记录

### 1. `0.2.1` 独立非 editable 冻结制品
- 版本：`0.2.1`、`schema: 6`、`editable: false`、`package_files: 68`
- `source_sha256`：`5db3be043f6839602b850cf72823bf6fdeb975db7e62cfa6ac4236f363a52b7f`
- `wheel_sha256`：`45f3d49219f6d30f5e865c308e76f8deecb3123764a7406f62576f808851f8c5`
- `lock_sha256`：`0bea01a999e40181a487494415f90ce0ce198a0d6e7df4b99cb0f18ccb78db96`
- 隔离 `-I` 冻结包测试：`wx-clawbot --version == 0.2.1`，`wx_clawbot.release verify` 通过，`test_antigravity_acp.py` + `test_antigravity_manager.py`（17/17）与 `test_multi_agent.py`（12/12）全部通过。
- 隐私扫描：全量 diff 与新增文件扫描私人路径、邮箱与 OAuth token 模式，结果 0 处匹配（`PRIVACY_CLEAN`）。

### 2. Git 正式发布与本机切换结果（2026-11-30 00:28 北京时间）
- **Git 发布与远端核验**：发布提交 `437e6dce37f5a26e8049a6be72a830b0c345d3d8`（`437e6dc`）已在 `dev` 提交、`main` 正常快进合并，并在 `main` 上创建固定 annotated tag `v0.2.1`（标签对象 `b88c5892e426e1b4a223c88a0c80bb1e9edda55e`，解引用至 `437e6dce37f5a26e8049a6be72a830b0c345d3d8`）；双分支与 `v0.2.1` 原子推送至 `origin` 后经 `git ls-remote` 独立核验一致，既有历史 tag 未移动。
- **一致性备份**：正常停服（`last_exit_code == 0`）并确认 `stopped` 与 `consumer_busy: false` 后，通过 SQLite `Connection.backup` 完成 13 表一致性备份（`schema 6`、`PRAGMA integrity_check=ok`、`foreign_key_check` 0 异常，161 条任务、900 条 Outbox、77 条已释放占用），同步备份私有配置、凭据、`native-controls/` 与原 `local.wx-clawbot.plist`（目录 `0700` / 文件 `0600`）。
- **正式制品切换与零进程复核**：将同一已验冻结包安装至全新独立非 editable 目录 `0.2.1-45f3d49219f6`（`source_sha256: 5db3be043f68...`、`wheel_sha256: 45f3d49219f6...`、`lock_sha256: 0bea01a999e4...`），原子更新 `local.wx-clawbot.plist` 并经 `plutil -lint` 校验后 `bootout`/`bootstrap`；**1.321 秒**恢复运行（PID `86618`、`cli --version == 0.2.1`、`managed.json` 源码摘要与冻结 manifest 精确一致），`antigravity` 进入 **`standby`**，实查 `pgrep -fl "agy acp --stdio"` 为 **0 进程**（旧常驻子进程已彻底消除）；12 项注册项目、161 条历史任务（含 2 条历史 `unknown` 未重放）、900 条 Outbox 与 77 条占用全部完整保持。

