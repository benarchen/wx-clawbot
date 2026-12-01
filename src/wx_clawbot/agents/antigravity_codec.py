"""Stateless protocol normalization, image encoding and model catalog helpers for Antigravity ACP."""

import base64
import os
import shutil
import urllib.parse
from pathlib import Path

from ..config import forbidden


EFFORT_SUFFIXES = ("minimal", "low", "medium", "high", "xhigh", "max", "ultra")
DEFAULT_AGY_TITLE = "Antigravity 会话"
_DEFAULT_IMAGE_PROMPT_PREFIX = "请结合当前对话上下文分析这张图片。"


def clean_title(value: object, default: str = DEFAULT_AGY_TITLE) -> str:
    if not isinstance(value, str):
        return default
    cleaned = value.replace("\ufffd", "").strip()
    return (cleaned or default)[:128]


def summarize_title(text: object, *, limit: int = 24, default: str = DEFAULT_AGY_TITLE) -> str:
    if not isinstance(text, str):
        return default
    stripped = text.strip()
    if not stripped:
        return default
    if stripped.startswith(_DEFAULT_IMAGE_PROMPT_PREFIX):
        return "图片分析"
    first_line = next((line.strip() for line in stripped.splitlines() if line.strip()), "")
    if not first_line:
        return default
    cleaned = "".join(ch if ch.isprintable() and ch not in "`*_" else " " for ch in first_line)
    compact = " ".join(cleaned.split())
    if not compact:
        return default
    if len(compact) <= limit:
        return compact
    return compact[:limit].rstrip() + "…"


def in_hidden_temp(path: Path, roots: set[Path]) -> bool:
    for root in roots:
        if path.is_relative_to(root):
            rel = path.relative_to(root)
            if any(part == ".tmp" or part.startswith(".tmp-") for part in rel.parts):
                return True
    return False


def discover_agy_executable(explicit: Path | None = None) -> Path | None:
    candidates = []
    if explicit is not None:
        candidates.append(explicit.expanduser())
    else:
        found = shutil.which("agy")
        if found:
            candidates.append(Path(found))
        local = Path.home() / ".local" / "bin" / "agy"
        if local not in candidates:
            candidates.append(local)
    for candidate in candidates:
        try:
            resolved = candidate.resolve(strict=True)
        except OSError:
            continue
        if resolved.is_file() and os.access(resolved, os.X_OK):
            return resolved
    return None


def canonicalize_agy_cwd(raw: object) -> Path | None:
    if not isinstance(raw, str) or not raw or "\0" in raw:
        return None
    attempts = [raw]
    if "%" in raw:
        decoded = urllib.parse.unquote(raw)
        if decoded != raw and "\0" not in decoded:
            attempts.append(decoded)
    for candidate in attempts:
        path = Path(candidate)
        if not path.is_absolute():
            continue
        try:
            resolved = path.resolve(strict=True)
        except (OSError, ValueError):
            continue
        if resolved.is_dir() and not forbidden(resolved):
            return resolved
    return None


def encode_image_file(path: Path) -> dict:
    raw = path.read_bytes()
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif raw.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    else:
        raise ValueError("Unsupported image format; only static PNG/JPEG allowed")
    return {
        "type": "image",
        "data": base64.b64encode(raw).decode("ascii"),
        "mimeType": mime,
    }


def extract_config_map(config_options: list | None) -> dict[str, dict]:
    result = {}
    if not isinstance(config_options, list):
        return result
    for item in config_options:
        if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"]:
            result[item["id"]] = item
    return result


def permission_command_summary(params: dict) -> str:
    tool_call = params.get("toolCall") if isinstance(params.get("toolCall"), dict) else {}
    title = tool_call.get("title")
    raw_input = tool_call.get("rawInput") if isinstance(tool_call.get("rawInput"), dict) else {}
    cmd = raw_input.get("CommandLine") or raw_input.get("command") or title or tool_call.get("name") or "工具调用"
    return str(cmd).strip()[:512] or "工具调用"


def build_model_catalog(available_models: list[dict], config_options: list[dict]) -> dict[str, dict]:
    cfg = extract_config_map(config_options)
    model_cfg = cfg.get("model") or {}
    options = model_cfg.get("options") if isinstance(model_cfg.get("options"), list) else []
    efforts_by_base: dict[str, list[str]] = {}
    for item in available_models:
        mid = item.get("modelId") if isinstance(item, dict) else None
        if not isinstance(mid, str) or not mid:
            continue
        matched_base = None
        matched_effort = None
        for opt in options:
            base = opt.get("value") if isinstance(opt, dict) else None
            if isinstance(base, str) and mid.startswith(base + "-"):
                suffix = mid[len(base) + 1:]
                if suffix in EFFORT_SUFFIXES:
                    matched_base, matched_effort = base, suffix
                    break
        if matched_base and matched_effort:
            efforts_by_base.setdefault(matched_base, [])
            if matched_effort not in efforts_by_base[matched_base]:
                efforts_by_base[matched_base].append(matched_effort)
    catalog: dict[str, dict] = {}
    for opt in options:
        if not isinstance(opt, dict) or not isinstance(opt.get("value"), str):
            continue
        base = opt["value"]
        display = str(opt.get("name") or base)
        efforts = efforts_by_base.get(base, [])
        catalog[base] = {
            "model": base,
            "display": display,
            "efforts": efforts,
            "default_effort": efforts[0] if efforts else None,
        }
    if not catalog:
        for item in available_models:
            if isinstance(item, dict) and isinstance(item.get("modelId"), str):
                mid = item["modelId"]
                catalog[mid] = {
                    "model": mid,
                    "display": str(item.get("name") or mid),
                    "efforts": [],
                    "default_effort": None,
                }
    return catalog


def build_thread_dict(
    session_id: str,
    cwd: Path,
    *,
    title: str = "Antigravity 会话",
    loaded: bool = False,
    active: bool = False,
) -> dict:
    return {
        "id": session_id,
        "sessionId": session_id,
        "cwd": str(cwd),
        "name": title[:128],
        "preview": title[:128],
        "status": {"type": "active" if active else ("idle" if loaded else "notLoaded")},
        "canAcceptDirectInput": True,
        "agent": "antigravity",
    }


def resolve_model_request_from_catalog(
    catalog: dict[str, dict],
    model_name: str,
    reasoning: str | None = None,
) -> tuple[str, str | None, dict]:
    target_base = None
    target_effort = reasoning
    if model_name in catalog:
        target_base = model_name
    else:
        for base, entry in catalog.items():
            for eff in entry["efforts"]:
                if model_name == f"{base}-{eff}":
                    target_base = base
                    if target_effort is None:
                        target_effort = eff
                    break
            if target_base:
                break
    if target_base is None:
        raise KeyError(model_name)
    entry = catalog[target_base]
    if target_effort is not None:
        if not entry["efforts"]:
            raise LookupError("无可选思考等级")
        if target_effort not in entry["efforts"]:
            raise LookupError(",".join(entry["efforts"]))
    return target_base, target_effort, entry
