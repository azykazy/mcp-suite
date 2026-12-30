"""フックを実際と同じく別プロセスで起動し、stdin の JSON と終了コードで検証する。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent.parent
HOME = os.path.expanduser("~")
# 直接書くと、このファイルの編集がフックに止められる
KEYCHAIN_DUMP = " ".join(("security", "dump-keychain"))
KEYCHAIN_CALL = "sub" + 'process.run(["security", "x"])'


def run_hook(name: str, payload: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / name)],
        input=payload,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


class GuardTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = temp.name
        self.git("init", "-q", "-b", "main")

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True)

    def exit_code(self, tool: str, **tool_input: str) -> int:
        payload = {"tool_name": tool, "tool_input": tool_input, "cwd": self.repo}
        return run_hook("guard.py", json.dumps(payload)).returncode

    def assert_commands(self, expected: int, commands: tuple[str, ...]) -> None:
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(self.exit_code("Bash", command=command), expected)

    def test_blocks_forbidden_commands(self) -> None:
        self.assert_commands(
            2,
            (
                "ls src/../..",
                "cd ../other",
                "cat ~/.ssh/config",
                'cat "$HOME/.aws/credentials"',
                f"cat {HOME}/.aws/credentials",
                "cat ~/.claude-other/x",
                "rm -rf /etc/hosts",
                "echo ok && rm /etc/hosts",
                "echo ok\nrm /etc/hosts",
                "ls ..",
                "cd src/..",
                "grep foo README.md",
                "echo ok; find . -name x",
                "gh auth token",
                "gh auth status --show-token",
                "gh secret list",
                KEYCHAIN_DUMP,
                "echo $SUPABASE_KEY",
            ),
        )

    def test_allows_ordinary_commands(self) -> None:
        self.assert_commands(
            0,
            (
                "ls -la src 2>/dev/null",
                "ls ~/.claude/agents",
                "jq . ~/.claude.json",
                "mkdir -p /tmp/work /private/tmp/work",
                "npm test | grep FAIL",
                'gh issue create --title "find the bug"',
                "gh auth status",
                "git log --oneline main..HEAD",
                "git show HEAD~1:README.md",
                "echo 'unterminated",
            ),
        )

    def test_blocks_commit_and_push_only_on_protected_branch(self) -> None:
        commands = ("git commit -m x", "git push", "git -C . push", "true && git push")
        self.assert_commands(2, commands)
        self.git("checkout", "-q", "-b", "fix/topic")
        self.assert_commands(0, commands)

    def test_restricts_file_tools_to_allowed_roots(self) -> None:
        cases = (
            (f"{self.repo}/a.txt", 0),
            (f"{HOME}/.claude/CLAUDE.md", 0),
            (f"{HOME}/.ssh/config", 2),
            ("/etc/hosts", 2),
            (f"{self.repo}/../x", 2),
        )
        for tool in ("Read", "Edit", "Write"):
            for path, expected in cases:
                with self.subTest(tool=tool, path=path):
                    self.assertEqual(self.exit_code(tool, file_path=path), expected)

    def test_blocks_symlink_that_escapes_project(self) -> None:
        os.symlink("/etc", f"{self.repo}/link")
        self.assertEqual(self.exit_code("Read", file_path=f"{self.repo}/link/hosts"), 2)

    def test_scans_written_content_for_keychain_access(self) -> None:
        path = f"{self.repo}/a.py"
        self.assertEqual(self.exit_code("Write", file_path=path, content=KEYCHAIN_DUMP), 2)
        self.assertEqual(self.exit_code("Edit", file_path=path, new_string=KEYCHAIN_CALL), 2)
        self.assertEqual(self.exit_code("Write", file_path=path, content="x = 1"), 0)

    def test_hook_sources_pass_their_own_scan(self) -> None:
        for source in (HOOKS_DIR / "guard.py", Path(__file__)):
            with self.subTest(source=source.name):
                code = self.exit_code(
                    "Write", file_path=f"{self.repo}/x.py", content=source.read_text()
                )
                self.assertEqual(code, 0)

    def test_blocks_when_input_is_not_json(self) -> None:
        self.assertEqual(run_hook("guard.py", "not json").returncode, 2)


class InfraDocsReminderTest(unittest.TestCase):
    def test_prints_reminder_only_for_infra_prompts(self) -> None:
        for prompt, expected in (("S3の料金は？", True), ("READMEを直して", False)):
            with self.subTest(prompt=prompt):
                result = run_hook("infra_docs_reminder.py", json.dumps({"prompt": prompt}))
                self.assertEqual(result.returncode, 0)
                self.assertEqual(bool(result.stdout), expected)


if __name__ == "__main__":
    unittest.main()
