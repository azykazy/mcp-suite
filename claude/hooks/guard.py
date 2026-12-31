#!/usr/bin/env python3
"""Claude Code の PreToolUse フック。禁止対象の操作を exit 2 でブロックする。"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from typing import Any, NamedTuple

HOME = os.path.expanduser("~")
CLAUDE_HOME = os.path.join(HOME, ".claude")
BLOCK_EXIT_CODE = 2
PROTECTED_BRANCHES = frozenset({"main", "master"})
MCP_PREFERRED_COMMANDS = frozenset({"grep", "find", "tree"})
PATH_COMMANDS = frozenset({"ls", "mkdir", "rm", "cp", "mv"})
SHELL_OPERATORS = frozenset("();<>|&\n")

HOME_PATH = re.compile(
    r"(?:(?<![\w/])~|\$HOME\b|\$\{HOME\}|" + re.escape(HOME) + r")/[^\s\"'();|&<>]*"
)
GIT_WRITE = re.compile(r"\bgit\s+(?:-\S+\s+(?:[^\s-]\S*\s+)?)*(?:commit|push)\b")
KEYCHAIN_COMMAND = re.compile(
    r"security\s+(?:find-generic-password|find-internet-password|dump-keychain)"
)
# 1行にまとめると、このファイル自体の編集が検査に引っかかる
KEYCHAIN_CODE = re.compile(
    r"(?:subprocess|os\.popen|os\.system|execSync|child_process)"
    r"[^\n]*[\s\"'\[(]security[\s\"']"
)
SECRET_WORDS = re.compile(r"[Kk]eychain|SUPABASE_(?:URL|ANON_KEY|KEY)")
GH_SECRET_COMMANDS = (
    (re.compile(r"\bgh\s+auth\s+token\b"), "gh auth token は認証トークンを露出させます"),
    (
        re.compile(r"\bgh\s+auth\s+status\b[^\n;|&]*\s(?:-t|--show-token)\b"),
        "gh auth status --show-token は認証トークンを露出させます",
    ),
    (
        re.compile(r"\bgh\s+secret\s+(?:get|list)\b"),
        "gh secret はシークレット情報を露出させます",
    ),
)


class Segment(NamedTuple):
    tokens: tuple[str, ...]
    is_piped: bool


def git_output(cwd: str, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", cwd, *args], capture_output=True, text=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def allowed_roots(cwd: str) -> tuple[str, ...]:
    candidates = (
        git_output(cwd, "rev-parse", "--show-toplevel") or cwd,
        os.environ.get("CLAUDE_PROJECT_DIR", ""),
        CLAUDE_HOME,
        CLAUDE_HOME + ".json",
        "/tmp",
        tempfile.gettempdir(),
        "/dev/null",
    )
    return tuple(os.path.realpath(path) for path in candidates if path)


def is_allowed(path: str, cwd: str, roots: tuple[str, ...]) -> bool:
    expanded = re.sub(r"^\$(?:HOME\b|\{HOME\})", "~", path)
    resolved = os.path.realpath(os.path.join(cwd, os.path.expanduser(expanded)))
    return any(resolved == root or resolved.startswith(root + os.sep) for root in roots)


def split_segments(command: str) -> tuple[Segment, ...]:
    """コマンド列を演算子で区切る。引用符が閉じていない場合は空を返す。"""
    lexer = shlex.shlex(command, posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:
        return ()

    segments: list[Segment] = []
    current: tuple[str, ...] = ()
    is_piped = False
    for token in tokens:
        if not token or not set(token) <= SHELL_OPERATORS:
            current = (*current, token)
        elif "<" not in token and ">" not in token:
            segments.append(Segment(current, is_piped))
            current, is_piped = (), token in {"|", "|&"}
    return tuple(s for s in (*segments, Segment(current, is_piped)) if s.tokens)


def check_file(tool_input: dict[str, Any], cwd: str) -> str | None:
    path = tool_input.get("file_path") or ""
    if path and ".." in path.split("/"):
        return f"[セキュリティ] 上位ディレクトリへのアクセスは禁止です: {path}"
    if path and not is_allowed(path, cwd, allowed_roots(cwd)):
        return f"[アクセス制限] プロジェクト外へのアクセスは禁止です: {path}"

    content = "\n".join(tool_input.get(key) or "" for key in ("content", "new_string"))
    if KEYCHAIN_COMMAND.search(content) or KEYCHAIN_CODE.search(content):
        return "[セキュリティ] Keychain アクセスコードの書き込みは禁止です。"
    return None


def check_secrets(command: str) -> str | None:
    for pattern, reason in GH_SECRET_COMMANDS:
        if pattern.search(command):
            return f"[セキュリティ] 危険なコマンドをブロックしました: {reason}"
    if any(p.search(command) for p in (KEYCHAIN_COMMAND, KEYCHAIN_CODE, SECRET_WORDS)):
        return "[セキュリティ] Keychain・シークレットへの直接アクセスは禁止です。"
    return None


def check_paths(command: str, segments: tuple[Segment, ...], cwd: str) -> str | None:
    tokens = [token for segment in segments for token in segment.tokens]
    if "../" in command or any(t == ".." or t.endswith("/..") for t in tokens):
        return "[セキュリティ] 上位ディレクトリへのアクセスは禁止です (.. を検出)"

    arguments = [
        token
        for segment in segments
        if os.path.basename(segment.tokens[0]) in PATH_COMMANDS
        for token in segment.tokens[1:]
        if token.startswith("/")
    ]
    roots = allowed_roots(cwd)
    for path in (*HOME_PATH.findall(command), *arguments):
        if not is_allowed(path, cwd, roots):
            return f"[アクセス制限] プロジェクト外へのアクセスは禁止です: {path}"
    return None


def check_bash(tool_input: dict[str, Any], cwd: str) -> str | None:
    command = tool_input.get("command") or ""
    segments = split_segments(command)

    if reason := check_secrets(command) or check_paths(command, segments, cwd):
        return reason
    if GIT_WRITE.search(command):
        branch = git_output(cwd, "branch", "--show-current")
        if branch in PROTECTED_BRANCHES:
            return (
                f"[ブランチ保護] {branch} への直接コミット/プッシュは禁止です。"
                "作業ブランチを作成してください。"
            )
    for segment in segments:
        name = os.path.basename(segment.tokens[0])
        if name in MCP_PREFERRED_COMMANDS and not segment.is_piped:
            return (
                f"[MCP優先ルール] Bash の '{name}' は禁止です。"
                "mcp-tools の対応ツールを使用してください。"
            )
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError as error:
        print(f"[guard] フック入力を解析できません: {error}", file=sys.stderr)
        return BLOCK_EXIT_CODE

    tool_input = payload.get("tool_input") or {}
    cwd = payload.get("cwd") or os.getcwd()
    check = check_bash if payload.get("tool_name") == "Bash" else check_file
    reason = check(tool_input, cwd)
    if reason:
        print(reason, file=sys.stderr)
        return BLOCK_EXIT_CODE
    return 0


if __name__ == "__main__":
    sys.exit(main())
