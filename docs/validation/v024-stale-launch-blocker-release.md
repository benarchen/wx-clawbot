# `0.2.4`：失效可见创建记录阻塞解除发布与本机切换归档

- **记录时间**：2026-12-01 23:58（北京时间 `Asia/Shanghai`）
- **版本与存储基线**：`0.2.4` / SQLite `schema 6` / 路由快照 `version 2`
- **治理目标**：彻底解决陈年未完成 `launches/*.json` 记录（目标目录已物理删除或创建超过 10 分钟且已证实无对应存活启动子进程）永久阻塞微信 `/project` 自动撤销与 `/project remove` 的问题，同时严格保留活跃启动、存活进程与缺字段记录的保守阻塞保护。

---

## 一、核心改动摘要

1. **精准失效启动记录判定（`src/wx_clawbot/project_registry.py`）**：
   - 在 `launch_blockers()` 中跳过 `.boot.json` 文件，新增 `STALE_LAUNCH_TTL_SECONDS = 600.0`、`_launch_process_alive()`（复用 `hosts/process.py:read_process()` 精确核对 `pid` 与启动时间戳，防 PID 复用）及 `_launch_record_stale()`。
   - 仅当未完成启动记录满足「目标目录已从磁盘物理删除（`missing_directory`）」或「创建时间已超 10 分钟（`600` 秒）」**且**已证实不存在匹配存活启动子进程时放行；10 分钟内的新启动、仍有匹配活进程的启动、`.boot.json` 异常无法核验以及无时间／目录字段的保守记录仍保持阻塞。
2. **契约与回归测试**：同步 `docs/project-management.md` 与 `README.md`；在 `tests/test_runtime_stability_ux.py` 增补 `T-12`，覆盖目录已删、10 分钟内活跃、超时死进程、超时活进程及最小保守记录 5 种场景。

---

## 二、验证结果汇总

### 1. 离线全量门禁（`scripts/check.py`）
- `unittest`：**1093 项**（净增 `T-12`，耗时 55.16 秒，0 失败 / 0 错误 / 0 跳过）
- `compile`、`dependencies`、`diff`、`documents`：全部 `exit 0`；隐私扫描 0 命中。

### 2. `0.2.4` 独立非 editable 冻结制品与隔离校验
- 版本：`0.2.4`、`schema: 6`、`editable: false`、`package_files: 68`
- `source_sha256`：`df1582e21af16cb8bc909e8218bce05c3ca578c27f032c15ca04f4cc19602791`
- `wheel_sha256`：`21434118c7e4e641e9f64ec99d5d6c28e2a5c116306481f66ad01101e4425c40`
- `lock_sha256`：`0bea01a999e40181a487494415f90ce0ce198a0d6e7df4b99cb0f18ccb78db96`
- 隔离 `-I` 校验：`wx-clawbot --version == 0.2.4`，`wx_clawbot.release verify` 通过，`test_runtime_stability_ux.py`（12/12）+ `test_project*.py`（72/72）共 **84/84** 全部通过。

---

## 三、Git 发布与本机切换结果（2026-12-01 23:55--23:58 北京时间）

- **Git 发布与远端核验**：发布提交 `6316bfa75ed456ab36c3c7cf0aa73f08b13d9aec`（`6316bfa`）已在 `dev` 提交、`main` 正常快进合并，并在 `main` 创建固定 annotated tag `v0.2.4`（标签对象 `a42e85ad5e3e4e0f80e7f85a8e018ae8736f31ce`，解引用至 `6316bfa75ed456ab36c3c7cf0aa73f08b13d9aec`）；`dev`、`main` 与 `v0.2.4` 原子推送至 `origin` 后经 `git ls-remote` 独立核验一致，`v0.2.3` 等既有 tag 未移动。
- **一致性备份**：正常请求停服并 `launchctl bootout` 确认 `stopped` 且 `consumer_busy: false` 后，通过 SQLite `Connection.backup` 完成 13 表一致性备份至私有 `backups/pre-0.2.4-20261201-2357/`（`schema 6`、`PRAGMA integrity_check=ok`、`foreign_key_check` 0 异常：161 条任务、953 条 Outbox、77 条已释放占用、517 条 Inbox、946 条投递尝试、14 条交互、2 条异步追问），同步备份私有 `config.json`、`credentials.json`、`managed.json`、11 份 `native-controls/` 记录与原 `local.wx-clawbot.plist`（目录 `0700` / 文件 `0600`）。
- **正式制品切换与独立核验**：使用同一已验冻结包目录 `0.2.4-21434118c7e4` 原子更新 `local.wx-clawbot.plist` 并经 `plutil -lint` 校验后 `launchctl bootstrap`；**1.250 秒**启动恢复（PID `85242`、`cli --version == 0.2.4`、`managed.json` 源码摘要 `df1582e21af1...` 与冻结 manifest 精确一致），经短暂宿主核验后稳定处于 `host: ready`、`native: ready`、`antigravity: standby`（0 个存活 `agy acp --stdio` 进程）；10 项注册项目、11 份控制记录、161 条任务（2 条历史 `unknown` 未重放）、953 条 Outbox 与 77 条占用全部完整保持。
- **验证限制**：本次未通过自动化向微信发送消息，实际撤销结果留待本人直接在微信发送 `/project` 验证。
