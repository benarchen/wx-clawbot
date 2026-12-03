# 标准收尾与正式发布工作流

本 SOP 承接 [AGENTS#标准收尾](../AGENTS.md#标准收尾) 的具体执行顺序与核验门禁。讨论、引用或修改本文件均不触发执行；如本人限定“仅提交”“仅 Git 收尾”或“不部署”，严格按限定裁剪步骤。

## 阶段 1：改动核对、离线验收与隐私自检

1. **确认基线与工作区**：确认当前位于 `dev` 分支，核对本次纯净改动范围，不混入无关未提交变更。
2. **版本与元数据对齐**：如变更版本，同步核对 `pyproject.toml`、`src/wx_clawbot/__init__.py`，并在 `.venv` 执行离线 editable 刷新以核对 `importlib.metadata.version("wx-clawbot") == __version__`（不手改 `egg-info`）。
3. **全量离线校验**：执行 `.venv/bin/python scripts/check.py`，确认 `unittest`（测试数非零且无跳过）、`compileall`、`pip check`、`git diff --check` 与 `documents` 全部通过。
4. **文档与隐私复核**：按 [文档维护触发](../docs/README.md#维护触发与核对) 同步受影响现行文档与 [ROADMAP](../ROADMAP.md)（架构图 Mermaid 改动须重新渲染 SVG 并视觉检查）；检查公开内容不含真实配置、密钥、身份、正文、私人路径或数据库。

## 阶段 2：提交 `dev` 与冻结制品验证

1. **纯净提交 `dev`**：按具体路径暂存并提交至 `dev`（中文说明改动、原因与影响；禁用 `-A` / `.` / `-u` / `-a`）。
2. **构建冻结制品**：按 [ENG01 操作卡](../docs/operations.md#eng01独立运行制品与开发隔离) 在全新项目 `.tmp/` 路径先看计划再 `--apply` 生成冻结 `wheel` 与 `release.json`，核对精确 `wheel-sha256` 与非 editable 隔离加载。
3. **未验收阻断**：任何必要离线、真实原生或本人手机验收未完成前，停止在此阶段并明确汇报阻塞，**不得合入 `main`**。

## 阶段 3：`main` 合并、固定 Tag 与远端同步

1. **合并到 `main`**：将通过验收的发布内容正常合并至 `main`（不改写历史）。
2. **创建固定 annotated tag**：在 `main` 的准确发布提交上创建一次 annotated tag；**绝不移动已发布 tag**。
3. **推送并核对远端**：推送 `dev`、`main` 与本次 tag，独立核验本地与远端提交、tag 指向一致。
4. 若本人限定“仅 Git 收尾”或“不部署”，跳过阶段 4，直接进入阶段 5 记录结果。

## 阶段 4：本机正式独立制品切换（仅限通过验收的同一冻结制品）

严格遵循 [备份与数据恢复](../docs/operations.md#备份账本升级与数据恢复)、[launchd 托管](../docs/operations.md#用户级-launchd-托管日志与卸载) 与 [ENG01 切换顺序](../docs/operations.md#eng01独立运行制品与开发隔离)：

1. **停服前核对与一致性备份**：确认无活动任务、待处理交互、在途发送与设置写操作后，正常停止唯一消费者并确认退出；使用 SQLite `Connection.backup` 并连同 `native-controls/`、原配置、plist 与逻辑摘要备份至私有全新目录（0700 / 0600），绝不覆盖旧备份。
2. **安装同一冻结制品**：使用阶段 2 核验的同一个 `wheel` 与 `wheel-sha256` 安装到全新私有 `<state-dir>/releases/<version>-<digest>/`，执行 `-I -m wx_clawbot.release verify` 核验 manifest（禁止原地更新运行中目录或用开发路径补包）。
3. **schema 门禁**：若 schema 不兼容，必须先取得独立迁移授权并执行 `migrate-state --apply`；**已有新写入时严禁用旧备份覆盖当前库**。
4. **更新本项目 plist 并切换**：仅修改本项目 Label 的 plist（替换解释器、manifest 与必要 `WorkingDirectory`，保留原 config、state-dir、Label、PATH 与日志策略），执行 `plutil -lint` 后 `bootout` 并 `bootstrap` 一次（绝不重启或托管 Codex、iTerm2 或微信）。
5. **切换后核验**：核对实际 argv / cwd、非 editable 包来源、父子 manifest、唯一消费者、schema、原任务／占用／`unknown`／冻结回执保护及依赖状态；**不自动发送测试消息**。

## 阶段 5：归档收尾记录与终态核对

1. **写入验证与进度记录**：将实际版本、冻结摘要、发布提交、tag 与本机切换／保护结果分别记入 `docs/validation/` 与 [ROADMAP](../ROADMAP.md)（区分设计、离线、真机与本机加载，不混写）。
2. **收尾文档提交与双分支同步**：提交收尾归档记录并同步 `dev`、`main` 与远端（不移动已发布 tag）。
3. **终态核对**：确认工作区干净、本地双分支与远端一致，清理本次新建的一次性构建临时目录（不触碰 `.tmp/` 内其他已有内容）。

## 异常与回退护栏

- 切换失败时保持服务停止、保留当前库与诊断证据；只可回退到兼容当前 schema 的独立旧制品及原参数，**不得自动重放 `unknown` 任务或覆盖已有新写入**。
- 遇到需本人实操验收、关键歧义或新重大风险时立即暂停并说明阻塞点，不擅自越界推进。
