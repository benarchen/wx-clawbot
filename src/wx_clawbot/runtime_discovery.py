"""Discover only the existing managed daemon through the installed official CLI."""

import json
import os
import shutil
import subprocess
from pathlib import Path


class RuntimeDiscoveryError(ValueError):
    """Bounded, non-sensitive runtime discovery failure classification."""

    def __init__(self, message: str, *, code: str):
        super().__init__(message)
        self.code = code


NATIVE_ERROR_HINTS: dict[str, str] = {
    "cli_missing": "未找到 Codex CLI，请先安装并确认 PATH 包含 codex",
    "daemon_not_running": "Codex 本地后台服务未启动，请在本机终端运行 codex app-server daemon start",
    "daemon_inspect_failed": "无法查询 Codex 本地后台服务状态，请在本机运行 codex app-server daemon version 核对",
    "daemon_metadata_invalid": "Codex 后台服务元数据无效，请核对 Codex CLI 安装状态",
    "codex_home_missing": "Codex 配置目录不存在或未配置",
    "codex_home_mismatch": "当前 Codex 后台服务属于其他 CODEX_HOME",
    "version_unsupported": "当前 Codex 版本尚未通过协议基线核验",
    "connection_failed": "Codex 连接断开或握手失败，正在自动重连",
}


def describe_native_error(code: str | None) -> str:
    if not code:
        return ""
    return NATIVE_ERROR_HINTS.get(code, "")


def classify_native_error(error: BaseException) -> str:
    stack = [iter((error,))]
    for _ in range(64):
        while stack:
            child = next(stack[-1], None)
            if child is not None:
                break
            stack.pop()
        else:
            break
        if isinstance(child, BaseExceptionGroup):
            stack.append(iter(child.exceptions))
            continue
        if isinstance(child, RuntimeDiscoveryError):
            return child.code
        if isinstance(child, FileNotFoundError):
            return "codex_home_missing"
        if isinstance(child, ValueError):
            text = str(child)
            if "verified schema baseline" in text:
                return "version_unsupported"
            if "another Codex home" in text:
                return "codex_home_mismatch"
    return "connection_failed"


def discover_runtime(codex_home: Path):
    codex = shutil.which("codex")
    if codex is None:
        raise RuntimeDiscoveryError("Codex CLI unavailable", code="cli_missing")
    try:
        resolved_home = codex_home.expanduser().resolve(strict=True)
    except OSError:
        raise RuntimeDiscoveryError("Codex home directory is absent", code="codex_home_missing") from None
    env = dict(os.environ, CODEX_HOME=str(resolved_home))
    try:
        result = subprocess.run([codex, "app-server", "daemon", "version"], env=env,
                                capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        raise RuntimeDiscoveryError("Existing daemon cannot be inspected", code="daemon_inspect_failed") from None
    if result.returncode or len(result.stdout) > 65536:
        stderr_lower = (result.stderr or "").lower()
        if ("failed to connect" in stderr_lower or "no such file or directory" in stderr_lower
                or "not running" in stderr_lower):
            raise RuntimeDiscoveryError("Existing daemon is not running", code="daemon_not_running")
        raise RuntimeDiscoveryError("Existing daemon cannot be inspected", code="daemon_inspect_failed")
    try:
        report = json.loads(result.stdout)
    except ValueError:
        raise RuntimeDiscoveryError("Daemon metadata is invalid JSON", code="daemon_metadata_invalid") from None
    if not isinstance(report, dict) or report.get("status") != "running":
        raise RuntimeDiscoveryError("Existing daemon is not running", code="daemon_not_running")
    for name in ("socketPath", "managedCodexPath"):
        if not isinstance(report.get(name), str) or not Path(report[name]).is_absolute():
            raise RuntimeDiscoveryError("Daemon metadata lacks an absolute endpoint or executable",
                                        code="daemon_metadata_invalid")
    return Path(report["socketPath"]), Path(report["managedCodexPath"])
