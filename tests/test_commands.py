import unittest
import re

from wx_clawbot.commands import ALIASES, CommandError, parse_command
from wx_clawbot.controller import HELP


class CommandTests(unittest.TestCase):
    def test_help_covers_every_supported_command_and_alias_with_parseable_syntax(self):
        samples = {"help": "", "project": "", "model": "", "agent": "", "cd": " fixture",
                   "new": " 标题", "sessions": " keyword", "focus": " 1", "status": " t-fixture",
                   "stop": " t-fixture", "approve": " r-fixture", "deny": " r-fixture",
                   "answer": " q-fixture answer"}
        documented = set(re.findall(r"`/([a-z]+)(?:\s[^`]*)?`", HELP))
        self.assertEqual(documented, set(samples) | set(ALIASES) | {"uf"})
        self.assertNotIn("/project add", HELP)
        self.assertNotIn("/project remove", HELP)
        self.assertNotIn("/project check", HELP)
        for hidden in ("/projects", "/attach", "/detach", "/send", "/codex", "/agy", "/fast", "/unfocus"):
            self.assertNotIn(hidden, HELP)
        for name, args in samples.items():
            with self.subTest(command=name):
                self.assertEqual(parse_command("/" + name + args).name, name)
        for alias, name in ALIASES.items():
            self.assertEqual(parse_command("/" + alias + samples[name]).name, name)
        self.assertEqual(parse_command("/uf"), parse_command("/focus off"))

    def test_ordinary_text_is_preserved_including_code_and_shell_characters(self):
        text = "检查以下命令，不执行：\n  echo '$HOME'; $(touch NEVER)\n"
        result = parse_command(text)
        self.assertEqual(result.name, "message")
        self.assertEqual(result.text, text)

    def test_aliases_have_the_same_command_meaning(self):
        for short, full, arguments in (("ss", "sessions", " fixture"),
                                       ("f", "focus", " 1"),
                                       ("f", "focus", " off")):
            self.assertEqual(parse_command("/" + short + arguments), parse_command("/" + full + arguments))
        self.assertEqual(parse_command("/uf"), parse_command("/focus off"))
        self.assertEqual(parse_command("/focus OFF"), parse_command("/focus off"))

    def test_model_fast_and_agent_commands_parse_cleanly(self):
        self.assertEqual(parse_command("/model fast").argument, "fast")
        self.assertEqual(parse_command("/model fast").text, "get")
        self.assertEqual(parse_command("/model fast on").text, "on")
        self.assertEqual(parse_command("/model fast off").text, "off")
        self.assertEqual(parse_command("/agent").argument, "status")
        self.assertEqual(parse_command("/agent restart").argument, "restart")
        self.assertEqual(parse_command("/project add demo --alias d").name, "project")
        self.assertEqual(parse_command("/project remove d").name, "project")

    def test_migrated_commands_return_clear_hints_and_deleted_commands_are_unknown(self):
        migrated = {
            "/codex status": "/agent",
            "/agy status": "/agent",
            "/agy restart": "/agent restart",
            "/agent status": "/agent",
            "/fast": "/model fast",
            "/fast on": "/model fast",
            "/unfocus": "/focus off",
            "/projects": "/project",
            "/project check": "wx-clawbot project check",
        }
        for text, expected_hint in migrated.items():
            with self.subTest(text=text):
                with self.assertRaises(CommandError) as ctx:
                    parse_command(text)
                self.assertIn(expected_hint, str(ctx.exception))
        for removed in ("/attach 1", "/a 1", "/detach", "/ua", "/send 1 hi", "/s 1 hi"):
            with self.subTest(removed=removed):
                with self.assertRaises(CommandError) as ctx:
                    parse_command(removed)
                self.assertIn("未知命令", str(ctx.exception))

    def test_directory_spaces_and_unicode_title_remain_text(self):
        self.assertEqual(parse_command("/cd /example/project with spaces").argument, "/example/project with spaces")
        self.assertEqual(parse_command("/new 架构分析 $(do-not-run)").argument, "架构分析 $(do-not-run)")

    def test_unknown_commands_and_command_shape_errors_are_not_tasks(self):
        for text in ("/rm -rf example", "/unknown", "/", "/focus 0", "/focus",
                     "/focus 1 task", "/focus off extra", "/uf extra", "/cd", "/help extra",
                     "/approve", "/deny request extra", "/status first second",
                     "/model fast toggle", "/agent foo"):
            with self.subTest(text=text), self.assertRaises(CommandError):
                parse_command(text)

    def test_answers_keep_exact_request_id_and_multi_question_json(self):
        text = '{"q1":["option"],"q2":["自由文本"]}'
        result = parse_command("/answer r-fixture " + text)
        self.assertEqual(result.argument, "r-fixture")
        self.assertEqual(result.text, text)

    def test_empty_control_chars_and_oversized_inputs_are_rejected(self):
        for value in (None, "", "  ", "bad\0input", "x" * 32001, "/new " + "x" * 129,
                      "/answer r-fixture", "/focus 9999999"):
            with self.subTest(value=type(value).__name__), self.assertRaises(CommandError):
                parse_command(value)
