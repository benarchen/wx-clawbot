# wx-clawbot 项目规范

## 项目定位与核心功能

通过本人微信选择本机多个注册项目中的准确 Codex 或 Antigravity（`agy`）原生对话，提交任务、接收结果并处理交互的 macOS 单用户桥接工具。技术栈为 Python 3.14、`asyncio`、iTerm2 官方 SDK、Codex 原生协议、Antigravity `agy acp --stdio` 与标准库 SQLite。

- 微信本人绑定、项目注册管理（`/project` 显式刷新自动双向同步）与多 Agent 会话路由（`/cd`、`/new`、`/sessions`、`/focus <序号|off>`）；iTerm2 仅用于 Codex 可见创建与桌面操作。
- Codex 原生队列与 Antigravity 零常驻待机／按需单飞拉起／空闲与安全间隙回收，跨 Agent 共享仓库级占用互斥锁。
- 文本与单张静态 JPEG／PNG 入站、同步审批／追问与异步追问补充、按选中会话生效的控制命令（`/model`、`/model fast`、`/agent`、`/agent restart`、`/status`），以及独立非 editable 冻结制品托管。
- 范围边界：单用户本机工具，不建 Web UI、云服务、多用户、群聊或多 Agent 编排；同消息图文、多图／其他媒体与图片结果回传不在当前范围。

## 核心目录结构

```text
wx-clawbot/
├── src/wx_clawbot/        # 桥接核心实现（CLI、路由、执行调度、SQLite 账本与托管）
│   ├── agents/            # Codex 原生协议与 Antigravity ACP 协议／生命周期管理
│   ├── channels/          # 微信 HTTPS 协议、本人绑定与媒体通道（不含路由／Agent 逻辑）
│   └── hosts/             # iTerm2 连接、生命周期与 Codex 可见会话握手
├── tests/                 # 离线单元与契约测试；fixtures/ 存脱敏样本；integration/ 存显式验收入口
├── scripts/               # 离线检查（check.py）与冻结制品构建（build_release.py），不连微信／原生／生产
├── config/                # 无身份、无密钥的配置与托管模板（真实配置与数据存于私有状态根）
├── docs/                  # 现行产品、架构、专题契约、运维与验收文档（diagrams/ 存派生 SVG；archive/ 存只读旧档）
└── workflows/             # 项目专属 AI 执行 SOP（发布收尾、真实原生／真机验收）
```

## 核心工作流

分支采用 `dev`／`main`：开发与阶段提交在 `dev`，经核验的发布内容正常合并至 `main` 并打固定 annotated tag，再同步双分支与 tag；未验收实现不直接进入 `main`。同一时间只推进一个 Goal，默认不委派。

```text
[1] 需求与契约确认（PRD／专题契约／.tmp/goals/ 清单）  ->  docs/README.md
 |
 v
[2] dev 实现与离线验证（定向回归 + scripts/check.py）  ->  docs/testing.md
 |
 v
[3] 真实原生／真机验收（按需，须本人具体授权）  ->  workflows/live-acceptance.md
 |
 v
[4] 标准收尾（dev 提交 -> 冻结制品 -> main 与 tag -> 本机切换）  ->  workflows/release-closeout.md
```

## 文档入口

- 项目说明与使用手册：[README.md](README.md)（只写真实可用能力，按需读取）
- 当前进度与验证快照：[ROADMAP.md](ROADMAP.md)（唯一进度源，跨阶段接手或更新前读取）
- 项目专属 AI 工作流：[workflows/README.md](workflows/README.md)（发布收尾与真机验收 SOP）
- 文档总导航与专题索引：[docs/README.md](docs/README.md)（架构、PRD、全部专题契约与维护触发）
- 开发、测试与运维：[docs/development.md](docs/development.md)、[docs/testing.md](docs/testing.md)、[docs/operations.md](docs/operations.md)
- 安全边界与第三方许可：[SECURITY.md](SECURITY.md)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

## 约定与注意事项

- **环境与依赖**：固定 macOS、Python 3.14（`>=3.14,<3.15`）、`.venv` 与完整哈希 `requirements.lock`（构建后端锁定 `setuptools==80.9.0`）；不放宽版本或绕过哈希锁，版本变更后在 `.venv` 刷新 editable 元数据，不手改 `egg-info`。
- **标杆与禁区**：`docs/diagrams/` 的 SVG 仅由 `docs/architecture-design.md` 的 Mermaid 派生，禁止手改或嵌系统字体，改后重渲染并视觉核查；`docs/archive/` 与 `docs/reference/` 不作现行真源；`.codex-attachments/` 排除版本控制；自有代码／文档采用 MIT，新增依赖或变更分发前复核 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)（如 `iterm2` 为 GPLv2+）。
- **路由、查询与同步隔离**：普通消息只投微信明确选中且核验通过的原生会话，桌面焦点切换或关窗不自动改投、不凭标题／目录／时间猜会话；`/sessions` 为纯查询不改状态／不拉宿主，`/focus off`（`/uf`）退焦；`/project` 显式刷新才同步总目录第一层合法子目录，启动／重连不扫描。细则见 [身份契约](docs/native-session-identity.md) 与 [命令契约](docs/command-contract-proposal.md)。
- **队列、占用与异步交互**：结果与仓库占用分离核验，超时／关窗／空队列不能单独解锁，异常走 `admission-release` 审计入口（不直接改库清锁）；桌面忙碌排队走专用入口；异步追问采用补充语义（非暂停或审批）。细则见 [桌面队列](docs/desktop-queue-contract.md) 与 [异步追问](docs/async-questions.md)。
- **控制命令、宿主与多 Agent**：`/model`（含 `list`/`set`/`fast`）与 `/agent` 仅作用于选中会话，拒绝时不转普通任务，账号额度与会话 token 分列（见 [控制契约](docs/native-controls.md)）；iTerm2 仅合法 `/cd`／`/new` 按需拉起且不写持久偏好；`agy acp --stdio` 零常驻待机／按需单飞／空闲与安全间隙回收，活跃任务与待审绝不误杀；launchd 仅管理本项目 Label，不托管 Codex／iTerm2。
- **项目管理、规则与文档同步**：注册仅维护已有目录关联且双端一致，取消注册不绕过占用保护（见 [项目管理](docs/project-management.md)）；项目规则采用[原生限制契约](docs/project-rules.md#已确认的原生限制契约)；迭代收尾按 [维护触发](docs/README.md#维护触发与核对) 同步消费者，区分设计、离线、真机与本机加载，保留 P／V 编号与被引用锚点。

## 项目红线

- **严禁伪造接入与自动重放**：禁止复制历史、另开后台会话、从 `notLoaded` 存档恢复对象冒充持续接入或伪造成功回执；`unknown` 状态绝不自动重放，投递重试不得重跑任务。
- **严禁跨项目读取与隐私入库**：绝不读取、参考、复用或修改 `openclaw-local` 的代码、配置、凭据与服务；真实配置、密钥、身份、正文、数据库、日志、会话与私人路径不得进入代码、fixture、提交或历史。
- **严禁擅自修改宿主与全局环境**：桥接与测试不自动修改 Codex／Antigravity 全局配置、认证、Skills、插件、模型、显示偏好或 iTerm2 持久偏好。
- **严禁自动化操作微信客户端**：微信客户端由本人手动操作；除本人针对具体动作主动要求外，Agent 不得通过 UI 打开、点击、输入、复制、登录、处理弹窗或重启微信；额外测试消息须获单次授权，不把客户端退出无证据归因于风控。
- **严禁污染正式运行态与用户终端**：正式运行采用独立非 editable 目录并核对同一 release manifest，禁止原地更新或以开发路径补包；schema 不兼容时禁止用旧备份覆盖已有新写入。真实原生测试须获授权，默认仅 1 专用窗口／至多 2 命名标签及临时项目，只清已核归属的自有资源，不触碰用户工作会话；离线测试不得替代真实原生或手机验收。

## 常用命令与验证

安装与开发诊断：

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/wx-clawbot doctor --config /absolute/path/to/private/config.json
```

日常局部改动（定向单测或纯文档校验）：

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_<module>.py' -v
.venv/bin/python -I -c 'from pathlib import Path; import runpy; runpy.run_path("scripts/check.py").get("documents")(Path.cwd())'
git diff --check
```

跨模块核心改动或发布前（全量离线校验，报告写入 `.tmp/check/`，须测试数非零且无跳过）：

```bash
.venv/bin/python scripts/check.py
```

真实原生与手机真机验收入口不自动执行，流程与前置条件见 [workflows/live-acceptance.md](workflows/live-acceptance.md) 与 [docs/testing.md](docs/testing.md)。

## 标准收尾

当本人明确要求“完成收尾工作”“接下来收尾”或其他明显表示执行项目收尾的指令时，视为授权在本次任务范围内连续完成以下操作，无需逐项重复确认（逐步执行核验卡见 [workflows/release-closeout.md](workflows/release-closeout.md) 与 [运维操作卡](docs/operations.md#eng01独立运行制品与开发隔离)）：

1. 核对改动范围，完成必要验证、受影响文档与 ROADMAP 更新，以及公开内容和隐私检查。
2. 将本次代码及相关文档提交到 `dev`。
3. 完成版本定版与冻结制品验证，将通过验收的发布内容正常合并到 `main`。
4. 在 `main` 的准确发布提交上创建一次 annotated tag；已发布 tag 保持不动。
5. 推送 `dev`、`main` 及本次 tag，并独立核验远端一致。
6. 将本机运行版本切换为本次通过验收的同一正式独立制品，完成备份、实际加载、服务状态及旧数据保护核验（“最新版本”指本次通过验收的正式制品，而非任意开发代码）。
7. 记录实际发布与部署结果，同步相关文档，提交收尾记录并同步双分支与远端；核对终态且不移动已发布 tag。

标准收尾不跳过验收，不扩大功能范围。若本人限定“仅提交”“仅 Git 收尾”或“不部署”，以当次限定为准；讨论、引用这些指令或要求修改本规则本身不触发执行。仅当验收需本人配合、存在关键歧义或出现新重大风险时暂停询问；未验收内容不得合入 `main`，不得自动重放未知任务或覆盖已有新数据。
