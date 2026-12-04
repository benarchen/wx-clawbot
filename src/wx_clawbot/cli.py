"""Read-only diagnostics, explicit binding and an owner-only foreground bridge."""

import argparse
import asyncio
import json
import platform
import re
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version as package_version
from pathlib import Path

from . import __version__
from .agents.antigravity import discover_agy_executable
from .agents.base import normalize_agent
from .config import ConfigError, load_config, load_projects


def probe_host() -> dict:
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-m", "wx_clawbot.hosts.iterm2"],
            capture_output=True, text=True, timeout=20,
        )
        if result.returncode == 0:
            return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        return {"status": "unavailable", "error_type": "AuthenticationTimeout"}
    except (OSError, ValueError):
        pass
    return {"status": "failed", "error_type": "ProbeFailed"}


def doctor(config: Path | None = None, *, iterm: bool = False) -> tuple[dict, bool]:
    codex = shutil.which("codex")
    version = None
    if codex:
        try:
            result = subprocess.run([codex, "--version"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and re.fullmatch(r"codex-cli [0-9]+\.[0-9]+\.[0-9]+", result.stdout.strip()):
                version = result.stdout.strip().splitlines()[0]
        except (OSError, subprocess.TimeoutExpired):
            pass
    report = {"version": __version__, "python": platform.python_version(),
              "codex_version": version, "config": "not_checked"}
    codex_ok = version is not None
    deps_ok = True
    dependencies = {}
    for name in ["iterm2", "protobuf", "websockets", "segno", "cryptography", "Pillow"]:
        try:
            dependencies[name] = package_version(name)
        except PackageNotFoundError:
            dependencies[name] = None
            deps_ok = False
    report["dependencies"] = dependencies
    git = shutil.which("git")
    report["git"] = "available" if git else "unavailable"
    base_ok = deps_ok and git is not None
    if codex:
        try:
            result = subprocess.run([codex, "app-server", "daemon", "version"],
                                    capture_output=True, text=True, timeout=5)
            runtime = json.loads(result.stdout) if result.returncode == 0 else {}
            if not isinstance(runtime, dict):
                raise ValueError("Invalid daemon status")
            from .agents.codex import SUPPORTED_SERVER_VERSIONS, is_supported_server_version
            report["runtime"] = {"status": "running" if runtime.get("status") == "running" else "unavailable"}
            for key in ("cliVersion", "appServerVersion"):
                value = runtime.get(key)
                report["runtime"][key] = value if isinstance(value, str) and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value) else None
            app_version = runtime.get("appServerVersion")
            report["runtime"]["verified_schema"] = app_version in SUPPORTED_SERVER_VERSIONS if isinstance(app_version, str) else False
            report["runtime"]["compatible"] = is_supported_server_version(app_version)
            if runtime.get("status") != "running" or not report["runtime"]["compatible"]:
                codex_ok = False
        except (OSError, ValueError, subprocess.TimeoutExpired):
            report["runtime"] = {"status": "unavailable"}
            codex_ok = False
    iterm_ok = True
    if iterm:
        report["iterm2"] = probe_host()
        iterm_ok = report["iterm2"].get("status") == "connected"
    config_ok = True
    default_agent = "codex"
    if config is not None:
        try:
            cfg = load_config(config)
            report["project_count"] = len(cfg.projects)
            report["default_agent"] = cfg.default_agent
            report["config"] = "valid"
            default_agent = cfg.default_agent
        except ConfigError as exc:
            report["config"] = "invalid"
            report["error"] = str(exc)
            config_ok = False
    if default_agent == "antigravity" and config_ok:
        agy_report = doctor_antigravity()
        report["antigravity"] = agy_report
        ok = base_ok and iterm_ok and config_ok and agy_report["status"] == "available"
    else:
        ok = base_ok and codex_ok and iterm_ok and config_ok
    return report, ok


def doctor_antigravity() -> dict:
    agy = discover_agy_executable()
    if agy is None:
        return {"status": "not_installed", "version": None}
    agy_version = None
    try:
        result = subprocess.run([str(agy), "--version"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0 and result.stdout.strip():
            agy_version = result.stdout.strip().splitlines()[0][:64]
    except (OSError, subprocess.TimeoutExpired):
        pass
    return {"status": "available" if agy_version else "unavailable", "version": agy_version}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="wx-clawbot")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    project = commands.add_parser("project", help="管理已有目录的项目注册")
    project_actions = project.add_subparsers(dest="project_action", required=True)
    for action_name in ("init", "list", "add", "remove", "check"):
        action = project_actions.add_parser(action_name)
        action.add_argument("--state-dir", type=Path, default=Path.home() / "Library" / "Application Support" / "wx-clawbot")
        action.add_argument("--config", type=Path)
        if action_name in {"add", "remove"}:
            action.add_argument("name")
        if action_name == "add":
            action.add_argument("--alias", default="")
        if action_name == "init":
            action.add_argument("--root", required=True)
            action.add_argument("--apply", action="store_true")
            action.add_argument("--confirm", default="")
        if action_name == "check":
            action.add_argument("--request", default="")
        if action_name == "list":
            action.add_argument("--prune", action="store_true", help="自动撤销本机已删除且无活动占用的注册项目")
            action.add_argument("--sync", action="store_true", help="自动同步总目录新增子目录并撤销已删除且无活动占用的注册项目")
    check = commands.add_parser("doctor", help="只读核对本机版本与项目配置")
    check.add_argument("--config", type=Path)
    check.add_argument("--iterm2", action="store_true", help="显式测试 iTerm2 API，可能触发脚本授权")
    check.add_argument("--state-dir", type=Path, help="只读检查本项目运行目录和账本权限")
    local_status = commands.add_parser("status", help="只读查看本项目实例、任务与回执计数，不显示正文或身份")
    stop = commands.add_parser("stop", help="请求已核验的桥接自行退出，保留所有原生终端")
    retry = commands.add_parser("retry-reply", help="默认只读检查单条回执；显式准备投递重试，不执行任务")
    retry.add_argument("event_id")
    retry.add_argument("--apply", action="store_true", help="前台停止后，显式准备所选回执的下一次投递")
    retry.add_argument("--confirm-possible-duplicate", action="store_true", help="明确接受 unknown 回执可能已送达造成重复")
    for action in (local_status, stop, retry):
        action.add_argument("--state-dir", type=Path,
                            default=Path.home() / "Library" / "Application Support" / "wx-clawbot")
    native = commands.add_parser("native-probe", help="只读测试既有 Codex Unix WebSocket 握手")
    native.add_argument("--socket", required=True, type=Path)
    migration = commands.add_parser("migrate-state", help="默认只读检查本项目账本升级计划")
    migration.add_argument("--state-dir", type=Path,
                            default=Path.home() / "Library" / "Application Support" / "wx-clawbot")
    migration.add_argument("--apply", action="store_true", help="显式执行已授权升级；先验证备份，要求前台已停止")
    maintenance = commands.add_parser("maintain-state", help="默认只读查看程序自有已结记录的保留期计划")
    maintenance.add_argument("--state-dir", type=Path,
                            default=Path.home() / "Library" / "Application Support" / "wx-clawbot")
    maintenance.add_argument("--apply", action="store_true", help="显式授权清理七天正文／三十天已结摘要，要求前台停止")
    admission_report = commands.add_parser("admission-report", help="只读查看准确任务的仓库占用与处置摘要，不连接原生")
    admission_release = commands.add_parser("admission-release", help="默认只读；显式核验原生终态后释放占用，不改写未知结果")
    for action in (admission_report, admission_release):
        action.add_argument("--state-dir", type=Path, default=Path.home() / "Library" / "Application Support" / "wx-clawbot")
        action.add_argument("--task-id", required=True)
    admission_release.add_argument("--apply", action="store_true", help="要求已授权、前台停止和完整原生证据，不强制解锁")
    admission_release.add_argument("--confirm-report", help="admission-report 返回的准确确认摘要")
    admission_release.add_argument("--reason", help="本次明确处置理由，最多 512 字符")
    admission_release.add_argument("--socket", type=Path)
    admission_release.add_argument("--codex-home", type=Path, default=Path.home() / ".codex")
    run = commands.add_parser("serve", help="前台运行本人微信与已注册项目桥接")
    run.add_argument("--config", required=True, type=Path)
    run.add_argument("--socket", type=Path, help="省略时只读发现既有 daemon，不自动启动")
    run.add_argument("--codex-executable", type=Path, help="省略时发现既有 daemon 的原生可执行文件")
    run.add_argument("--codex-home", type=Path, default=Path.home() / ".codex")
    run.add_argument("--agy-executable", type=Path, help="可选 Antigravity（agy）可执行文件路径；省略时自动发现")
    run.add_argument("--default-agent", choices=("codex", "agy", "antigravity"),
                     help="可选默认 Agent，覆盖配置中的 default_agent")
    run.add_argument("--state-dir", type=Path,
                     default=Path.home() / "Library" / "Application Support" / "wx-clawbot")
    wechat = commands.add_parser("wechat", help="独立微信登录与本人文本联调")
    actions = wechat.add_subparsers(dest="wechat_action", required=True)
    login = actions.add_parser("login", help="生成本项目二维码并前台等待，不发送消息")
    login.add_argument("--wait", type=int, default=300)
    login.add_argument("--fresh", action="store_true", help="明确刷新已过期二维码")
    login.add_argument("--open", action="store_true", help="用默认浏览器打开本地二维码页")
    login.add_argument("--verify-code-stdin", action="store_true", help="从管道读取手机配对码")
    bind = actions.add_parser("bind", help="扫码后明确确认本人测试账号")
    bind.add_argument("--confirm-self", required=True, action="store_true")
    bind.add_argument("--owner-fingerprint", required=True)
    echo = actions.add_parser("echo", help="仅回复本人发来的指定测试口令，不执行 Agent")
    echo.add_argument("--challenge", required=True)
    echo.add_argument("--count", type=int, default=2)
    echo.add_argument("--timeout", type=int, default=180)
    for action in (login, bind, echo):
        action.add_argument("--state-dir", type=Path,
                            default=Path.home() / "Library" / "Application Support" / "wx-clawbot")
    args = parser.parse_args(argv)
    if args.command == "project":
        from .project_control import project_operation
        from .project_registry import ProjectError
        from .channels.http import ProtocolError
        params = {name: getattr(args, name) for name in ("name", "alias", "apply", "confirm", "request") if hasattr(args, name)}
        if getattr(args, "prune", False):
            params["prune"] = True
        if getattr(args, "sync", False):
            params["sync"] = True
        if args.project_action == "init":
            params["root"] = args.root
        try:
            result = asyncio.run(project_operation(args.config or args.state_dir / "config.json",
                                                  args.state_dir, args.project_action, **params))
        except (ProjectError, ConfigError, ProtocolError, OSError) as exc:
            print(json.dumps({"status": "failed", "message": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if args.command in {"admission-report", "admission-release"}:
        from . import admission_ops
        try:
            result = admission_ops.report(args.state_dir, args.task_id) if args.command == "admission-report" else asyncio.run(
                admission_ops.release(args.state_dir, args.task_id, apply=args.apply,
                    confirm_report=args.confirm_report, reason=args.reason, socket=args.socket, codex_home=args.codex_home))
        except Exception as exc:
            print(json.dumps({"status":"failed","component":"admission","error_type":type(exc).__name__,
                "message":"请核对任务、账本版本、确认摘要、前台停止状态及原生终态证据；未强制释放占用。"},ensure_ascii=False))
            return 1
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if args.command in {"status", "stop", "retry-reply"}:
        from .operations import status, request_stop, retry_delivery
        try:
            if args.command == "status":
                report = status(args.state_dir)
            elif args.command == "stop":
                report = request_stop(args.state_dir)
            else:
                report = retry_delivery(args.state_dir, args.event_id, apply=args.apply,
                                        confirm_unknown=args.confirm_possible_duplicate)
        except Exception as exc:
            print(json.dumps({"status": "failed", "component": "state", "error_type": type(exc).__name__,
                              "message": "请核对私有目录权限、本人绑定、账本版本及前台是否已停止。"}, ensure_ascii=False))
            return 1
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1 if report["status"] == "no_verified_foreground" else 0
    if args.command in {"migrate-state", "maintain-state"}:
        from . import schema
        from .channels.private import load_credentials
        try:
            credentials = load_credentials(args.state_dir / "credentials.json")
            if args.command == "maintain-state":
                from .retention import maintain
                report = maintain(args.state_dir, credentials, apply=args.apply)
            else:
                report = schema.upgrade(args.state_dir, credentials) if args.apply else schema.inspect(args.state_dir, credentials)
        except Exception as exc:
            print(json.dumps({"status": "failed", "error_type": type(exc).__name__}, ensure_ascii=False))
            return 1
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    if args.command == "serve":
        from .service import serve, failure_report
        from .schema import UpgradeRequired

        def emit(value):
            print(json.dumps(value, ensure_ascii=False), flush=True)

        try:
            projects = load_projects(args.config)
            default_agent = normalize_agent(args.default_agent) if args.default_agent else None
            agy_executable = discover_agy_executable(args.agy_executable)
            if args.agy_executable is not None and agy_executable is None:
                raise ValueError("Explicit --agy-executable does not point to an executable file")
            asyncio.run(serve(projects, args.state_dir, args.socket,
                              args.codex_executable, args.codex_home, emit=emit, config_path=args.config,
                              agy_executable=agy_executable, default_agent=default_agent))
        except KeyboardInterrupt:
            emit({"status": "stopped", "native_terminals_preserved": True})
            return 130
        except UpgradeRequired:
            emit({"status": "upgrade_required", "message": "请先运行 migrate-state 只读查看计划；已有账本不会自动升级。"})
            return 2
        except Exception as exc:
            emit({"status": "failed", "failures": failure_report(exc),
                  "message": "前台桥接已停止；原生任务可能仍在执行，未知任务不会自动重放。"})
            return 1
        emit({"status": "stopped", "native_terminals_preserved": True})
        return 0
    if args.command == "wechat":
        return wechat_command(args)
    if args.command == "native-probe":
        from .agents.codex import CodexConnection

        async def probe_native():
            connection = await CodexConnection.connect(args.socket)
            try:
                return {"status": "connected", "server_version": connection.server_version}
            finally:
                await connection.close()

        try:
            report = asyncio.run(probe_native())
            ok = True
        except Exception as exc:
            report = {"status": "failed", "error_type": type(exc).__name__}
            ok = False
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if ok else 1
    report, ok = doctor(args.config, iterm=args.iterm2)
    if "antigravity" not in report:
        report["antigravity"] = doctor_antigravity()
    if args.state_dir is not None:
        from .operations import status
        try:
            report["state"] = status(args.state_dir)
        except Exception as exc:
            report["state"] = {"status": "invalid", "error_type": type(exc).__name__}
            ok = False
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def wechat_command(args) -> int:
    from .channels.diagnostics import echo
    from .channels.login import confirm_owner, login

    def emit(value):
        print(json.dumps(value, ensure_ascii=False), flush=True)

    try:
        if args.wechat_action == "login":
            code = None
            if args.verify_code_stdin:
                if sys.stdin.isatty():
                    raise ValueError("Pairing code must arrive through a private pipe")
                code = sys.stdin.read(32).strip()
            report = asyncio.run(login(args.state_dir, wait=args.wait, fresh=args.fresh,
                                       open_page=args.open, verify_code=code))
        elif args.wechat_action == "bind":
            report = confirm_owner(args.state_dir, args.owner_fingerprint)
        else:
            report = asyncio.run(echo(args.state_dir, challenge=args.challenge,
                                      count=args.count, timeout=args.timeout, emit=emit))
        emit(report)
        return 0 if report.get("status") in {"connected", "owner_confirmed", "awaiting_owner_confirmation",
                                             "server_accepted_test_replies", "waiting", "need_verifycode"} else 1
    except KeyboardInterrupt:
        emit({"status": "stopped", "message": "前台联调已停止；未知投递不自动重试。"})
        return 130
    except Exception as exc:
        report = {"status": "failed", "error_type": type(exc).__name__}
        if getattr(exc, "category", None) in {"tls", "dns", "timeout", "network"}:
            report["category"] = exc.category
        emit(report)
        return 1
