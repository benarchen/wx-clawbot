# wx-clawbot 项目规范

## 项目定位与核心功能

通过本人微信选择本机多个注册项目中的准确 Codex 或 Antigravity（`agy`）原生对话，提交任务、接收结果并处理交互的 macOS 单用户桥接工具。技术栈为 Python 3.14、`asyncio`、iTerm2 官方 SDK、Codex 原生协议、Antigravity `agy acp --stdio` 与标准库 SQLite。

- 微信本人绑定、项目注册管理与多 Agent 会话路由（`/focus` 输入目标、`/attach` 独立观察、`/sessions` 纯查询、`/unfocus` 退焦），iTerm2 仅用于 Codex 可见创建与桌面操作。
- Codex 原生队列与 Antigravity 零常驻待机／按需单飞拉起／空闲与安全间隙回收及桥接串行队列，跨 Agent 共享仓库级占用互斥锁。
- 文本与单张静态 JPEG／PNG 入站、同步审批／追问与异步追问补充、按微信选中会话生效的控制命令（`/model`、`/fast`、`/agy restart`、状态查询）。
- 独立非 editable 冻结制品运行与用户级托管，开发检出与本机正式运行路径严格隔离。
- 范围边界：单用户本机工具，不建设 Web UI、云服务、多用户、群聊或多 Agent 编排；同消息图文、多图／其他媒体及图片结果回传不在当前范围。

## 核心目录结构

```text
wx-clawbot/
├── src/wx_clawbot/        # 桥接核心实现（CLI、路由、执行调度、SQLite 账本与托管）
│   ├── agents/            # Codex 原生协议与 Antigravity ACP 协议／生命周期管理
│   ├── channels/          # 微信 HTTPS 协议、本人绑定与媒体通道（不含路由／Agent 逻辑）
│   └── hosts/             # iTerm2 连接、生命周期与 Codex 可见会话握手
├── tests/                 # 离线单元与契约测试；fixtures/ 存脱敏样本；integration/ 存显式真机／合成验收入口
├── scripts/               # 离线检查（check.py）与冻结制品构建（build_release.py），不连接微信／原生／生产服务
├── config/                # 无身份、无密钥的配置与托管模板（真实配置与数据存于私有状态根）
├── docs/                  # 现行产品、架构、专题契约、运维与验收文档（diagrams/ 存 Mermaid 派生 SVG）
└── goals/                 # 各阶段 Goal 施工清单与历史交付记录
```

## 核心工作流

分支采用 `dev`／`main`：实现与阶段提交在 `dev`，经核验的发布内容正常合并至 `main` 并打固定 annotated tag，再同步双分支与 tag；未验收实现不直接进入 `main`。同一时间只推进一个 Goal，默认不委派。

```text
[1] 需求与契约确认（PRD／专题契约／Goal 施工清单）  ->  docs/README.md
 |
 v
[2] dev 实现与离线验证（定向回归 + scripts/check.py）  ->  docs/testing.md
 |
 v
[3] 真实原生／真机验收（按需，须专用资源与本人确认）  ->  docs/testing.md
 |
 v
[4] 标准收尾（文档核对 -> dev 提交 -> 冻结制品 -> main 合并与 tag -> 本机切换）  ->  AGENTS.md#标准收尾
```

## 文档入口

- 项目说明与使用手册：[README.md](README.md)（只写真实可用能力与用法，按需读取）
- 当前进度与验证快照：[ROADMAP.md](ROADMAP.md)（唯一进度源，跨阶段接手或更新进度前读取）
- 文档导航与维护触发：[docs/README.md](docs/README.md)（阅读路线、现行／历史分类与跨文档同步规则）
- 开发接手与测试验收：[docs/development.md](docs/development.md)、[docs/testing.md](docs/testing.md)
- 产品、架构与开发契约：[docs/product-design.md](docs/product-design.md)（P01--P14）、[docs/architecture-design.md](docs/architecture-design.md)、[docs/development-contracts.md](docs/development-contracts.md)（V00--V08）
- 核心专题契约：[docs/protocol-baseline.md](docs/protocol-baseline.md)、[docs/command-contract-proposal.md](docs/command-contract-proposal.md)、[docs/native-session-identity.md](docs/native-session-identity.md)、[docs/native-controls.md](docs/native-controls.md)、[docs/async-questions.md](docs/async-questions.md)、[docs/desktop-queue-contract.md](docs/desktop-queue-contract.md)、[docs/session-notifications.md](docs/session-notifications.md)、[docs/image-input.md](docs/image-input.md)、[docs/project-management.md](docs/project-management.md)、[docs/state-schema.md](docs/state-schema.md)
- 运维、安全与许可：[docs/operations.md](docs/operations.md)、[SECURITY.md](SECURITY.md)、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

## 约定与注意事项

- **环境与依赖**：使用 macOS、Python 3.14（`>=3.14,<3.15`）、项目 `.venv` 与带完整哈希的 `requirements.lock`（构建后端锁定 `setuptools==80.9.0`）；不放宽版本范围或绕过哈希锁，版本变更后须在 `.venv` 刷新 editable 元数据，不手改 `egg-info`。
- **路由与会话身份**：普通消息以微信明确选中的原生会话为目标，派发前核对原生代次、准确身份、注册 cwd、加载状态与接入能力；桌面焦点切换或关窗不自动改投，不从标题、目录或时间猜会话。用户主动关闭后，新会话须重新核验为新一轮，不沿用旧端点。
- **查询与订阅隔离**：`/sessions` 为纯查询，不改目标／订阅、不启动宿主、不触发对账；退出输入目标用 `/unfocus`，`/attach`／`/detach` 独立管理观察订阅，未获真实订阅确认不返回成功。已核验订阅收到审批／追问时保留原准确会话绑定，不因遮挡重扫猜身份，也不授予新路由／派发资格。
- **队列、占用与恢复**：排队与交互以原生运行时／桥接裁决点为准，桌面忙碌排队走专用入口（原 TUI 的 Enter／Tab 保持原生语义）。任务结果与仓库占用分离核验，释放占用不改写未知结果也不终止后续分页对账，仅依据准确终态与完整提交／队列核验（历史只读核验不授予新路由资格，超时、关窗或空队列不能单独解锁），异常须走 `admission-release` 审计入口，不直接改库清锁。
- **控制命令与额度**：`/model set <模型名称> [推理强度]`、`/fast` 等仅作用于微信选中会话，忙碌、竞争或写入门禁未通过时拒绝写请求，不将 slash 文本转为普通任务或终端按键。省略推理强度取当次模型目录默认（联合请求须同核两值并保留其他字段）；`/fast` 仅证原生设置确认，不承诺实际档位或提速；账号额度与会话 token 分列，仅取同运行时只读快照，不刷新认证或切账号；不支持的展示／审核指令不直接转发正文。
- **异步追问**：采用补充模式（不等于暂停或审批，不承诺跨端首答互斥）；仅预先登记且准确匹配的答案可纳入辅助输入，已知外部输入使旧入口失效，其他合并输入仍保持 `unknown`。
- **宿主与可见启动**：微信通道不依赖 iTerm2 就绪；后台只重连已运行 iTerm2，仅合法 `/cd`／`/new` 按需拉起（冷启动仅可用退出即失效进程参数抑制默认空窗，不写持久偏好）。可见新建须核验自有启动进程回执与唯一原生握手，宿主来源不得伪造；不猜测接管或关闭普通 Shell，用户恢复窗口不视为冗余窗口。
- **Antigravity 与托管**：`agy acp --stdio` 采用零常驻待机、按需单飞拉起与空闲／安全间隙回收，活跃任务与待处理审批绝不误杀。用户级托管仅管理本项目 Label，不托管或重启 Codex／iTerm2。
- **项目管理与规则契约**：注册仅维护已有目录关联，双端共用单份私有清单且须持久化与运行态一致；取消注册不得绕过占用保护，不删业务目录或历史，不自动重扫，不将注册范围当作系统沙箱。项目规则采用[原生限制契约](docs/project-rules.md#已确认的原生限制契约)，不承诺逐轮热更新或变化检测，不用摘要／复述冒充原生加载证明。
- **派生产物、文档与许可**：`docs/diagrams/` 的 SVG 仅从 `docs/architecture-design.md` 的 Mermaid 派生，禁止手改或嵌入系统字体，改后须重新渲染并视觉核查；`docs/reference/` 仅作参考，`.codex-attachments/` 排除版本控制。迭代收尾须按 [docs/README.md](docs/README.md#维护触发与核对) 同步受影响文档并做语义与共同事实核对，区分设计、实现、离线／原生／手机验收与本机部署，保留 P／V 编号、被引用路径和标题锚点。自有代码与文档采用 MIT，第三方依赖保持原授权（如 `iterm2` SDK 为 GPLv2+），新增依赖或变更分发前复核 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 项目红线

- **严禁伪造接入与自动重放**：禁止复制历史、另开后台会话、从 `notLoaded` 存档恢复对象冒充持续接入或伪造成功回执；`unknown` 状态绝不自动重放，投递重试不得重新执行任务。
- **严禁跨项目读取与敏感信息入库**：绝不读取、参考、复用或修改 `openclaw-local` 的代码、配置、凭据与服务；真实配置、密钥、身份、消息、数据库、日志、会话与私人路径不得进入代码、fixture、提交或历史。
- **严禁擅自修改宿主与全局环境**：桥接与测试不自动修改 Codex／Antigravity 全局配置、认证、Skills、插件、模型、显示偏好或 iTerm2 持久偏好。
- **严禁自动化操作微信客户端**：微信客户端由本人手动操作；除本人针对具体动作主动要求外，Agent 不得通过 UI 自动打开、切换、点击、输入、复制、登录、接受弹窗或重启微信；额外测试消息须取得具体发送授权，不把客户端退出无证据归因于风控。
- **严禁污染正式运行态与用户终端**：正式运行采用独立非 editable 版本目录并核对同一 release manifest，禁止原地更新运行中目录或以开发路径补充生产导入；schema 不兼容时禁止用旧备份覆盖已有新写入。真实原生测试须取得授权，默认仅用 1 个专用 iTerm2 窗口、至多 2 个命名测试标签及临时项目（涉及真实业务项目须单独授权），清理仅限已确认归属且终态核对完毕的测试资源，不触碰用户工作会话；离线／模拟测试不得替代真实原生或手机真机验收。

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
# 或分步执行：
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m compileall -q src tests scripts
.venv/bin/python -m pip check
git diff --check
```

真实原生与手机真机验收入口不自动执行，按需与前置条件见 [docs/testing.md](docs/testing.md)。

## 标准收尾

当本人明确要求“完成收尾工作”“接下来收尾”或其他明显表示执行项目收尾的指令时，视为授权在本次任务范围内连续完成以下操作，无需逐项重复确认：

1. 核对改动范围，完成必要验证、受影响文档与 ROADMAP 更新，以及公开内容和隐私检查。
2. 将本次代码及相关文档提交到 `dev`。
3. 完成版本定版与冻结制品验证，将通过验收的发布内容正常合并到 `main`。
4. 在 `main` 的准确发布提交上创建一次 annotated tag；已发布 tag 保持不动。
5. 推送 `dev`、`main` 及本次 tag，并独立核验远端一致。
6. 按[运维操作卡](docs/operations.md#eng01独立运行制品与开发隔离)，将本机运行版本切换为本次通过验收的正式独立制品，完成备份、实际加载、服务状态及旧数据保护核验。“最新版本”指本次通过验收的正式版本及同一冻结制品，不是任意最新开发代码。
7. 记录实际发布与部署结果，同步相关文档，将必要的收尾记录提交并同步双分支和远端；最终核对工作区、双分支及远端状态，不移动已发布 tag。

标准收尾不跳过验收，不扩大功能范围。若本人限定“仅提交”“仅 Git 收尾”或“不部署”，以当次限定为准；“仅 Git 收尾”执行适用的 Git 发布与记录核验，不切换本机版本。讨论、引用这些指令或要求修改本规则本身不触发执行。

可自主完成的前置工作持续推进；只有验收必须由本人配合、存在关键歧义或出现新的重大风险时，才说明具体阻塞并询问。不得将未验收内容合入 `main`，不得自动重放未知任务或覆盖已有新数据；其他操作仍遵循全局红线及本项目专项规则。
