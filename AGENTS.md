# wx-clawbot 项目规范

## 项目定位与核心功能

macOS 单用户桥接工具。本人绑定微信后，可在多个已注册的本机项目中选定 Codex 或 Antigravity（`agy`）原生对话，提交任务、处理交互并接收结果。

- 支持文本或单张静态 JPEG／PNG 入站、同步审批与追问、异步补充。不支持同消息图文、多图、其他媒体或图片结果回传。
- 不建 Web UI、云服务、多用户、群聊或多 Agent 编排。
- 核心使用 Python 3.14、`asyncio`、标准库 SQLite、Codex 原生协议和 `agy acp --stdio`。iTerm2 官方 SDK 仅用于 Codex 可见创建与桌面操作。

## 核心目录结构

```text
wx-clawbot/
├── src/wx_clawbot/   # CLI、路由、调度、SQLite 账本与托管
│   ├── agents/       # Codex 原生协议与 Antigravity ACP 生命周期
│   ├── channels/     # 微信 HTTPS、本人绑定与媒体，不含路由或 Agent 逻辑
│   └── hosts/        # iTerm2 连接、生命周期与 Codex 可见会话握手
├── tests/            # 离线单元与契约测试，fixtures/ 仅脱敏样本，integration/ 显式验收
├── scripts/          # check.py 离线校验与 build_release.py 冻结构建，不连微信、原生或生产
├── config/           # 无身份、无密钥的配置与托管模板，真实配置与数据在私有状态根
├── docs/             # 产品、架构、契约、运维与验收
└── workflows/        # 项目专属验收与发布流程
```

## 核心工作流

同一时间只推进一个 Goal，默认不委派。

1. 从[文档索引](docs/README.md)核对 PRD 和专题契约。启用 Goal 时使用 `.tmp/goals/` 清单。
2. 在 `dev` 开发和阶段提交，按[测试指南](docs/testing.md)选择下方验证命令。
3. 需要[真实原生或手机验收](workflows/live-acceptance.md)时，须获本人当次具体授权，不自动执行。
4. [标准收尾](#标准收尾)须由本人明确触发。未验收内容不得合入 `main`。

## 文档入口

- [README](README.md) 只写实际可用功能与用法，按需读取。[ROADMAP](ROADMAP.md) 是唯一进度源，跨阶段接手或更新前先读。
- [文档总索引](docs/README.md) · [工作流索引](workflows/README.md) · [开发指南](docs/development.md) · [测试指南](docs/testing.md) · [运维手册](docs/operations.md) · [安全边界](SECURITY.md) · [第三方许可](THIRD_PARTY_NOTICES.md)
- 迭代收尾按[维护触发](docs/README.md#维护触发与核对)同步受影响文档，区分设计、离线、真机与本机加载，保留 P／V 编号与引用锚点。

## 约定与注意事项

### 工程环境与文档

- 固定 Python `>=3.14,<3.15` 和构建后端 `setuptools==80.9.0`。不得放宽版本或绕过 `requirements.lock` 完整哈希校验。安装依赖和版本变更后刷新 editable 元数据均在 `.venv` 内执行，不手改 `egg-info`。
- 自有代码与文档采用 MIT。新增依赖或变更分发前复核[第三方许可](THIRD_PARTY_NOTICES.md)（`iterm2` 为 GPLv2+）。`.codex-attachments/` 不入 Git。
- `docs/archive/` 只读，与 `docs/reference/` 均不作现行依据。`docs/diagrams/` 的 SVG 仅从 `docs/architecture-design.md` 的 Mermaid 派生，源图改后须重渲染并视觉核查，禁止手改 SVG 或嵌入系统字体。

### 微信路由与项目管理

- 普通消息只投微信明确选中且通过[身份核验](docs/native-session-identity.md)的原生会话。桌面切换焦点或关窗不得改投，不凭标题、目录或时间猜测目标。
- 按[命令契约](docs/command-contract-proposal.md)，`/sessions` 只查询，不改状态、不拉宿主。`/focus <序号>` 选中会话，`/focus off`（`/uf`）退焦。
- [项目注册](docs/project-management.md)只关联已有目录，双端一致，取消注册不得绕过占用保护。仅微信 `/project` 或本机 CLI `project list --sync` 显式触发总目录第一层合法子目录双向同步，启动和重连不扫描。项目规则遵守[原生限制契约](docs/project-rules.md#已确认的原生限制契约)。
- [会话控制](docs/native-controls.md)只针对选中会话，包括 `/model`、`/model set`、`/model fast`（仅 Codex）和 `/agent`。账号额度与会话 token 分列。控制命令被拒绝时不转普通任务。
- `/model list` 查目录无需预先聚焦，但 Antigravity 无可用目录缓存时须先选择会话。`/agent restart` 无需聚焦，仅在空闲时回收 `agy`，活跃、排队或待审时拒绝回收。`/status` 查询桥接或任务状态。

### 队列、占用与宿主

- Codex 使用原生队列，桌面忙碌时走[专用排队入口](docs/desktop-queue-contract.md)。[异步追问](docs/async-questions.md)只补充信息，不暂停任务或代替审批。
- 跨 Agent 共享仓库互斥锁。结果与占用分开核验，超时、关窗或空队列均不能单独解锁。异常走 `admission-release` 审计，禁止直接改库清锁。
- iTerm2 仅由合法 `/cd` 或 `/new` 按需拉起。launchd 只管理本项目 Label，不托管 Codex 或 iTerm2。
- `agy` 待机零常驻，按需单飞拉起。存在活跃、排队任务或待审交互时禁止空闲回收与手动回收；达到最长存活时间后，仅允许在安全间隙轮换，不得中断活跃任务或待审交互。

## 项目红线

- **严禁伪造接入与自动重放**：禁止复制历史、另开后台会话、从 `notLoaded` 存档恢复对象冒充持续接入或伪造成功回执；`unknown` 状态绝不自动重放，投递重试不得重跑任务。
- **严禁跨项目读取与隐私入库**：绝不读取、参考、复用或修改 `openclaw-local` 的代码、配置、凭据与服务；真实配置、密钥、身份、正文、数据库、日志、会话与私人路径不得进入代码、fixture、提交或历史。
- **严禁擅自修改宿主与全局环境**：桥接与测试不自动修改 Codex／Antigravity 全局配置、认证、Skills、插件、模型、显示偏好或 iTerm2 持久偏好。
- **严禁自动化操作微信客户端**：微信客户端由本人手动操作；除本人针对具体动作主动要求外，Agent 不得通过 UI 打开、点击、输入、复制、登录、处理弹窗或重启微信；额外测试消息须获单次授权，不把客户端退出无证据归因于风控。
- **严禁污染正式运行态与用户终端**：正式运行采用独立非 editable 目录并核对同一 release manifest，禁止原地更新或以开发路径补包；schema 不兼容时禁止用旧备份覆盖已有新写入。真实原生测试须获授权，默认仅 1 专用窗口／至多 2 命名标签及临时项目，只清已核归属的自有资源，不触碰用户工作会话；离线测试不得替代真实原生或手机验收。

## 常用命令与验证

**安装与开发诊断**

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/wx-clawbot doctor --config /absolute/path/to/private/config.json
```

**局部改动**：按改动选择定向单测或文档校验，再检查差异。

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_<module>.py' -v
.venv/bin/python -I -c 'from pathlib import Path; import runpy; runpy.run_path("scripts/check.py").get("documents")(Path.cwd())'
git diff --check
```

**跨模块核心改动或发布前**：执行全量离线校验，测试数须非零且无跳过。报告写入 `.tmp/check/`。

```bash
.venv/bin/python scripts/check.py
```

## 标准收尾

本人明确要求“完成收尾工作”“接下来收尾”或同义指令时，视为授权在本次范围内按[发布工作流](workflows/release-closeout.md)连续执行以下阶段，无需逐项重复确认；仅当验收需本人配合、存在关键歧义或出现新重大风险时暂停询问。

标准收尾不跳过验收，不扩大功能范围；未验收内容不得合入 `main`，不得自动重放未知任务，无论 schema 是否兼容均不得用旧备份覆盖已有新写入。若本人限定“仅提交”“仅 Git 收尾”或“不部署”，以当次限定为准；讨论、引用或修改本规则不触发执行。

1. **提交**：核对范围，完成必要验证，更新受影响文档与 ROADMAP。检查公开内容与隐私后，将本次代码和文档提交到 `dev`。
2. **发布**：定版并验证冻结制品，验收通过后正常合并至 `main`。在 `main` 的准确发布提交上只创建一次 annotated tag，绝不移动已发布 tag。推送双分支与本次 tag，独立核验远端一致。
3. **本机切换**：“最新版本”仅指本次验收通过的同一正式独立制品。按[运维操作卡](docs/operations.md#eng01独立运行制品与开发隔离)备份并切换，核验实际加载、服务状态与旧数据保护。
4. **记录**：按实际发布与部署结果更新文档，提交收尾记录，同步双分支与远端并核对终态，不移动已发布 tag。
