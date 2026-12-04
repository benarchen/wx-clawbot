"""Fixed WeChat command grammar; ordinary text is never evaluated as shell."""

import re
import shlex
from dataclasses import dataclass

from .agents.base import normalize_agent


class CommandError(ValueError):
    pass


ALIASES = {"ss": "sessions", "f": "focus"}
NO_ARGUMENTS = {"help"}
OPTIONAL_TEXT = {"sessions", "new"}
OPTIONAL_ID = {"status", "stop"}
REQUEST_ID = re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
NATIVE_CONTROLS = frozenset({"model", "agent"})
MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/+-]{0,255}\Z")


@dataclass(frozen=True)
class Command:
    name: str
    argument: str = ""
    index: int | None = None
    text: str = ""
    reasoning: str | None = None
    agent: str | None = None


def parse_project(value, *, local=False):
    try:
        args = shlex.split(value)
    except ValueError:
        raise CommandError("项目参数引号无效，请用 /project 刷新列表。") from None
    action = args.pop(0) if args else "list"
    result = {"action": action}
    if action == "list":
        if args:
            raise CommandError("用法：/project。")
    elif action == "check":
        if not local:
            raise CommandError("微信端已移除 /project check，请用 /project 刷新列表，或在本机运行 wx-clawbot project check。")
        if len(args) == 2 and args[0] == "--request":
            result["request"] = args[1]
        elif args:
            raise CommandError("用法：project check [--request <请求 ID>]。")
    elif action == "remove":
        if len(args) != 1:
            raise CommandError("用法：/project remove <别名>。")
        result["name"] = args[0]
    elif action == "add":
        if len(args) not in {1, 3} or len(args) == 3 and args[1] != "--alias":
            raise CommandError("用法：/project add <目录名> [--alias <别名>]。")
        result["name"] = args[0]
        if len(args) == 3:
            result["alias"] = args[2]
    else:
        raise CommandError("用法：/project（隐藏子命令：add、remove）；初始化与检查请在本机操作。")
    return result


def parse_command(value: str) -> Command:
    if not isinstance(value, str) or not value.strip() or len(value) > 32000 or "\0" in value:
        raise CommandError("消息须为非空文本，且不超过 32000 个字符。")
    stripped = value.lstrip()
    if not stripped.startswith("/"):
        return Command("message", text=value)
    match = re.fullmatch(r"/([A-Za-z]+)(?:[ \t]+([\s\S]*))?", stripped)
    if match is None:
        raise CommandError("命令格式无效，请使用 /help。")
    raw_name = match[1]
    argument = match[2] or ""
    if raw_name == "uf":
        if argument.strip():
            raise CommandError("该命令不接受参数。")
        return Command("focus", argument="off")
    if raw_name == "unfocus":
        raise CommandError("该命令已合并，请改用 /focus off 或 /uf。")
    if raw_name == "projects":
        raise CommandError("该命令已移除，请改用 /project。")
    if raw_name == "fast":
        raise CommandError("该命令已合并，请改用 /model fast、/model fast on 或 /model fast off。")
    if raw_name == "codex":
        raise CommandError("该命令已合并，请改用 /agent 查看当前后端状态。")
    if raw_name == "agy":
        if argument.strip() == "restart":
            raise CommandError("该命令已合并，请改用 /agent restart。")
        raise CommandError("该命令已合并，请改用 /agent（或 /agent restart）。")
    name = ALIASES.get(raw_name, raw_name)
    if name in NATIVE_CONTROLS:
        argument = argument.strip()
        if name == "model":
            if argument in {"", "list"}:
                return Command(name, argument=argument or "get")
            if argument == "fast":
                return Command(name, argument="fast", text="get")
            fast_match = re.fullmatch(r"fast[ \t]+(on|off)", argument)
            if fast_match is not None:
                return Command(name, argument="fast", text=fast_match[1])
            list_match = re.fullmatch(r"list[ \t]+(codex|agy|antigravity)", argument, re.IGNORECASE)
            if list_match is not None:
                return Command(name, argument="list", agent=normalize_agent(list_match[1]))
            setting = re.fullmatch(r"set[ \t]+([^ \t\r\n]+)(?:[ \t]+([a-z][a-z0-9_-]{0,31}))?", argument)
            if setting and MODEL_ID.fullmatch(setting[1]):
                return Command(name, argument="set", text=setting[1], reasoning=setting[2])
            raise CommandError("用法：/model、/model list [codex|agy]、/model set <模型名称> [推理强度] 或 /model fast [on|off]；省略强度用模型目录默认。")
        if name == "agent":
            if argument == "":
                return Command(name, argument="status")
            if argument == "restart":
                return Command(name, argument="restart")
            if argument == "status":
                raise CommandError("该命令已精简，请改用 /agent（或 /agent restart）。")
            raise CommandError("用法：/agent 或 /agent restart；帮助请用 /help。")
    if name == "project":
        parse_project(argument)
        return Command(name, argument=argument)
    if name in NO_ARGUMENTS:
        if argument.strip():
            raise CommandError("该命令不接受参数。")
        return Command(name)
    if name in OPTIONAL_TEXT or name == "cd":
        argument = argument.strip()
        if name == "cd":
            if not argument:
                raise CommandError("请指定项目别名或目录。")
            agent = None
            cd_match = re.fullmatch(r"(.+?)[ \t]+(codex|agy|antigravity)", argument, re.IGNORECASE)
            if cd_match is not None:
                argument = cd_match[1].strip()
                agent = normalize_agent(cd_match[2])
            if len(argument) > 4096:
                raise CommandError("命令参数过长。")
            return Command(name, argument=argument, agent=agent)
        if name == "new":
            agent = None
            exact_agent = normalize_agent(argument) if argument else None
            if exact_agent is not None:
                agent = exact_agent
                argument = ""
            else:
                lead = re.fullmatch(r"(codex|agy|antigravity)[ \t]+([\s\S]+)", argument, re.IGNORECASE)
                if lead is not None:
                    agent = normalize_agent(lead[1])
                    argument = lead[2].strip()
            if len(argument) > 128:
                raise CommandError("命令参数过长。")
            return Command(name, argument=argument, agent=agent)
        if len(argument) > 4096:
            raise CommandError("命令参数过长。")
        return Command(name, argument=argument)
    if name in OPTIONAL_ID or name in {"approve", "deny"}:
        argument = argument.strip()
        if (not argument and name not in OPTIONAL_ID) or (argument and not REQUEST_ID.fullmatch(argument)):
            raise CommandError("请提供准确的请求或任务 ID。")
        return Command(name, argument=argument)
    if name == "focus":
        stripped_arg = argument.strip()
        if stripped_arg.lower() == "off":
            return Command(name, argument="off")
        target = re.fullmatch(r"([1-9][0-9]{0,5})(?:[ \t\r\n]([\s\S]*))?", stripped_arg)
        if target is None:
            raise CommandError("用法：/focus <序号> 或 /focus off（序号须为当前列表正整数）。")
        if (target[2] or "").strip():
            raise CommandError("该命令只接受一个会话序号或 off。")
        return Command(name, index=int(target[1]))
    if name == "answer":
        request = re.fullmatch(r"([^ \t]+)[ \t]+([\s\S]+)", argument.strip())
        if request is None or not REQUEST_ID.fullmatch(request[1]) or not request[2].strip():
            raise CommandError("请提供请求 ID 和回答。")
        return Command(name, argument=request[1], text=request[2])
    raise CommandError("未知命令，请使用 /help。")
