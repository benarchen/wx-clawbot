# wx-clawbot

通过本人微信选择本机多个注册项目中的准确 Codex 或 Antigravity（`agy`）对话，提交任务、接收结果并处理交互。iTerm2 用于 Codex 的可见创建和桌面操作；Antigravity 由官方 `agy acp --stdio` 协议在后台托管，桌面可通过提示中的 `agy --conversation <uuid>` 一键续接。微信选择独立于电脑当前画面，首次接入无需状态栏或终端标题显示 Session ID。

当前源码版本 `0.2.6`，运行账本 schema 6，路由快照 version 2。0.2.0 建立多 Agent 架构与对称治理（Codex 与 Antigravity 并行独立运行、各自升降级，支持纯 `agy` 无 Codex 独立启动、统一 `ControlJournal` 设置审计与 `admission-release` 占用处置）；0.2.1 为 `agy acp --stdio` 引入零常驻待机（`standby`）、按需单飞拉起、5 分钟空闲自动回收、40 分钟安全间隙轮换与子进程手动回收，杜绝后台旧进程覆写系统 Keychain 账号；0.2.2 进一步加固跨回收／崩溃审批代次隔离、生命周期并发租约、超长输出截断与全量文档真源对齐；0.2.3 根治 Codex 离线反复重建控制器引发的协程泄漏与 Antigravity 路由／列表丢失、Codex 断连误报、历史失效启动记录阻塞恢复，实现 `/project` 刷新受保护自动撤销已删除目录、`/cd` 未就绪前置拦截与别名错误区分、重构 `/status` 诊断卡片及 `agy` 卡片 ID 对齐与首条任务自动标题；0.2.4 进一步为 `launch_blockers()` 增补失效目录／超时无活进程启动记录识别，消除陈年僵尸启动记录永久阻塞项目撤销与自动清理；0.2.5 精简微信端命令集（21 个主命令压缩为 13 个，统一 `/agent`、`/agent restart`、`/model fast` 与 `/focus <序号|off>`，移除 `/attach`、`/detach`、`/send`、`/projects` 与微信端 `/project check` 并为迁移旧命令提供清晰指引），同时使 `/project` 显式刷新支持总目录第一层自动双向同步（自动注册新增目录并受占用保护撤销已删目录，CLI 新增 `--sync`）；0.2.6 恢复新版 Codex [单图输入](docs/image-input.md)，支持从 `0.177.4` 起、低于 `0.300.0` 的三段式正式版本；能力与边界见[开发契约](docs/development-contracts.md)，验收及发布运行结果见 [ROADMAP](ROADMAP.md)。

## 能力与前提

- 本人绑定、注册项目／合法目录、既有对话选择、持续选择与会话新建；支持多 Agent（Codex 与 Antigravity `agy`），配置 `default_agent` 默认 `codex`，可通过 `/cd <项目> agy`、`/new agy [标题]` 显式指定，后续可将默认切换为 `agy`。
- 支持总目录一层初始化、微信 `/project` 刷新自动双向同步（自动注册新增目录并受占用保护撤销已删目录，底部汇总增删提示）及本机 CLI `project list [--prune|--sync]/add/remove/check`，详见[项目管理](docs/project-management.md)。
- 原生队列（Codex）与桥接串行队列（Antigravity）、进展／文本结果、同步审批／追问、停止和恢复核对；Codex 与 Antigravity 共享仓库级占用互斥锁，unknown 不自动重放，投递失败不重新执行任务。
- 支持精简后的 `/model`、`/model list [codex|agy]`、`/model set <模型名称> [推理强度]`、`/model fast [on|off]`（Codex）、`/agent` 与 `/agent restart`。只改微信选中的会话，忙碌时拒绝；[原生命令](docs/native-controls.md)与[协议基线](docs/protocol-baseline.md)说明各后端版本及边界。
- 单张静态 JPEG／PNG 入站、原会话处理及文本结果（Codex 与 Antigravity 均支持）。逐原生版本的代码准入、schema、真实原生和手机证据见[兼容矩阵](docs/protocol-baseline.md)，不能把某版核心通过当作全部功能验收。

需要 macOS、Python 3.14、Git、既有受支持 Codex daemon 或已登录的 Antigravity CLI（`agy`），以及 Codex 可见创建所需的 iTerm2 Python API。电脑需开机联网，睡眠或关机期间不保证在线。注册根和已知准确 cwd 才在发现范围内，不递归搜索全部子目录／私人历史；详见[原生身份](docs/native-session-identity.md)。

当前面向本人、本机，支持 Codex 与 Antigravity（`agy`）；同消息图文、多图／其他媒体、图片结果回传、群聊／多用户、Web UI、云服务和多 Agent 编排不在已交付范围。Android 已验格式和 Mac 已知限制见[排版说明](docs/wechat-markdown.md)。

## 快速开始

以下是开发检出的安装与前台路线。日常托管用[独立非 editable 制品](docs/operations.md#eng01独立运行制品与开发隔离)，避免开发改动影响运行；不要同时启动前台与既有托管消费者。

1. 在仓库根准备项目环境，不安装全局 Python 包：

   ```sh
   python3.14 -m venv .venv
   .venv/bin/python -m pip install --require-hashes -r requirements.lock
   .venv/bin/python -m pip install --no-deps -e .
   ```

2. 按[配置模板](config/config.example.json)在本人私有目录准备配置，将 root 占位值换成真实绝对路径。默认私有状态根为用户 `Library/Application Support/wx-clawbot/`，目录 0700、敏感文件 0600，真实配置不入仓库。先只读诊断：

   ```sh
   .venv/bin/wx-clawbot doctor --config /absolute/path/to/private/config.json
   ```

   `runtime.verified_schema` 为 false 时先核对协议，不只修改版本列表。实际 server 版本以 daemon 为准，CLI 版本可以不同。显式 `doctor --iterm2` 可能触发脚本授权，不启用 API、不发终端输入。

3. 首次按[微信扫码与本人绑定](docs/wechat-protocol.md#前台扫码与本人联调)完成登录、核对对象和明确确认。已有本项目绑定可复用，不读取其他项目凭据。诊断 echo 不是 Agent 桥接，不能与 serve 同时占用绑定。

4. 开始前台运行，所有命令使用同一状态根；自定义目录加 `--state-dir`：

   ```sh
   .venv/bin/wx-clawbot serve --config /absolute/path/to/private/config.json
   ```

   既有旧库先执行 `migrate-state` 只读查看计划；serve 不自动升级。明确升级和备份步骤见[账本](docs/state-schema.md)。`--socket`、`--codex-executable`、`--codex-home`、`--agy-executable`、`--default-agent` 参数与可选环境变量（`WX_CLAWBOT_AGY_IDLE_TTL`、`WX_CLAWBOT_AGY_MAX_LIFETIME`、`WX_CLAWBOT_STRICT_NATIVE_VERSIONS`）见[运维手册](docs/operations.md#启动查询与退出)。

5. 本人微信逐条操作，等待明确回执：

   ```text
   /project
   /sessions
   /focus 1
   检查当前项目结构，先给建议，不修改文件。
   ```

   `1` 替换为本次列表的准确序号。`/sessions`（`/ss`）仅查询，保留输入目标，不启动 iTerm2 或唤醒待机 `agy`；序号十分钟有效。退出输入目标使用 `/focus off` 或 `/uf`。`/cd sample-one`（或 `/cd sample-one agy` 指定 Antigravity）复用或新建受管对话，`/new [codex|agy] [标题]` 在当前目录新建，`/agent` 查看当前选中会话后端状态，`/agent restart` 可在空闲时回收后台 `agy` 子进程；窗口出现不等于握手成功。全部命令和别名见[命令契约](docs/command-contract-proposal.md)。

6. 另一个普通 Shell 查询或正常停止桥接；原生任务可能继续：

   ```sh
   .venv/bin/wx-clawbot status
   .venv/bin/wx-clawbot stop
   ```

   等待 stopped、消费者锁释放及原 job 停止后再启动。托管安装、备份、迁移、版本切换和失败恢复见[运维](docs/operations.md)。

## 使用时需要分清的边界

会话状态与异常通知的原因、输入／观察影响、30 秒连接期限及持久去重见[通知说明](docs/session-notifications.md)；具体验收和运行状态以 ROADMAP 为准。

`/focus <序号>` 选择普通消息目标，`/focus off`（`/uf`）退出输入目标。桌面在同一 TUI 从 A 切到 B 不改变微信所选 A；A 仍准确加载可核验时继续，否则提示失败，不改投、不复制历史或恢复存档。接收时固定目标，后续切换不迁移旧任务。

同步追问的多题答案是原生题目 ID 到回答数组，例如 `{"choice":["PHONE_ALPHA"]}`；异步 `q-` 多题是全部题键到字符串，例如 `{"q1":"答案一","q2":"答案二"}`。按通知的准确 ID 使用 `/answer`，不要裸发选项猜请求。异步不保证任务暂停、模型采用或跨端首答互斥；门禁及期限见[异步契约](docs/async-questions.md)。

异步追问单独通知，不拼入最终答案；微信答复入口不可用时，提示准确项目、任务和原因，原任务仍可能继续。只有追问而没有正式答案时，结果会明确说明。

任务已接收、入队、原生执行完成、API accepted 和手机实际收到各有证据含义。`/status <任务 ID>` 分看结果、占用和投递；unknown 不自动重跑，少数异常按[准入处置](docs/operations.md#rec01-候选的准入诊断与受控切换)核验，不直接清锁。`/stop` 等待准确原生中断确认，不能保证所有已启动的系统子进程被杀死。

桌面忙碌时，另一个普通 Shell 可用核对过的原生入口：

```sh
codex queue --remote unix:///absolute/path/to/native-control.sock \
  --thread 'EXACT_NATIVE_THREAD_ID' --message '当前工作完成后，再检查测试结果'
```

先核 socket 和完整 native thread，不能拿桥接 s- 编号代替。原 TUI Enter／Tab 沿用原生语义，不作为统一队列入口；反例与边界见[桌面排队契约](docs/desktop-queue-contract.md)。

项目规则采用[原生限制契约](docs/project-rules.md#已确认的原生限制契约)：桥接不承诺规则热更新、变化检测或自动阻断。规则改变后本人明确新建可见会话并复验，旧队列不自动迁移／取消／重放。桥接不自动修改 Codex 全局设置，显示偏好由本人决定。

## 开发与文档

开发接手见[开发指南](docs/development.md)，按风险验证见[测试指南](docs/testing.md)。统一离线检查入口：

```sh
.venv/bin/python scripts/check.py
```

该入口不访问微信、不执行真实原生任务或切换生产服务。真实验收显式安排，不能用离线结果替代。文档总入口见[文档导航](docs/README.md)，其中包含 PRD、架构图、ADR、技术设计、运维、安全与需求追溯。

## 许可证

本项目自有代码和文档采用 [MIT License](LICENSE)。第三方依赖保持原授权；iterm2 Python SDK 声明 GPLv2+，自有 MIT 不代表完整组合产品可按 MIT 闭源再发行。清单与发行边界见[第三方声明](THIRD_PARTY_NOTICES.md)，信任与敏感数据见[安全说明](SECURITY.md)。
