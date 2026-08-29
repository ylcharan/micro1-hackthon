from __future__ import annotations

import ast
import io
import keyword
import re
import subprocess
import sys
import token
import tokenize
from pathlib import Path

from mergecite.models import numbered


class ToolError(RuntimeError):
    pass


class Worktree:
    def __init__(self, root: Path, diff: str, changed: list[str]) -> None:
        self.root = root
        self.diff = diff
        self.changed = changed

    def resolve(self, rel: str) -> Path:
        root = self.root.resolve()
        path = (self.root / rel).resolve()
        if not path.is_relative_to(root):
            raise ToolError(f"path escapes worktree: {rel}")
        return path

    def list_files(self) -> str:
        lines = []
        for path in sorted(self.root.rglob("*")):
            if not path.is_file():
                continue
            if any(part in {".venv", "__pycache__", ".pytest_cache"} for part in path.parts):
                continue
            lines.append(path.relative_to(self.root).as_posix())
        return "\n".join(lines)

    def read_file(self, rel: str, start: int | None = None, end: int | None = None) -> str:
        lines = self.resolve(rel).read_text(encoding="utf-8").splitlines()
        lo = (start or 1) - 1
        hi = end or len(lines)
        return _number_range(lines, lo, hi)

    def grep(self, pattern: str, glob: str = "*.py") -> str:
        regex = re.compile(pattern)
        hits: list[str] = []
        for path in self.root.rglob(glob):
            if not path.is_file():
                continue
            rel = path.relative_to(self.root).as_posix()
            try:
                for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                    if regex.search(line):
                        hits.append(f"{rel}:{i}: {line}")
            except UnicodeDecodeError:
                continue
        return "\n".join(hits[:80]) if hits else "(no matches)"

    def run_pytest(self) -> dict:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--tb=short"],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=60,
        )
        output = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
        return {
            "returncode": proc.returncode,
            "passed": proc.returncode == 0,
            "output": output[-8000:],
        }

    def find_callers(self, name: str) -> str:
        hits: list[str] = []
        for path in self.root.rglob("*.py"):
            rel = path.relative_to(self.root).as_posix()
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func = node.func
                    ident = None
                    if isinstance(func, ast.Name) and func.id == name:
                        ident = func.id
                    elif isinstance(func, ast.Attribute) and func.attr == name:
                        ident = func.attr
                    if ident:
                        hits.append(f"{rel}:{node.lineno}")
        return "\n".join(hits) if hits else f"(no callers of {name})"

    def is_pure_identifier_rename(self) -> bool:
        """Return true for a consistent local-name-only diff."""
        return _is_pure_identifier_rename(self.diff)

    def explore_pack(self) -> str:
        invariants = (self.root / "INVARIANTS.md").read_text(encoding="utf-8")
        pytest_result = self.run_pytest()
        excerpts: list[str] = []
        for rel in self.changed:
            path = self.root / rel
            if path.exists() and path.suffix in {".py", ".md"}:
                excerpts.append(f"## {rel}\n{numbered(path.read_text(encoding='utf-8'))}")
        names = _changed_def_names(self.diff)
        callers = []
        for name in names:
            callers.append(f"### {name}\n{self.find_callers(name)}")
        return "\n\n".join(
            [
                "# Unified diff (virtual citation path: DIFF)\n" + numbered(self.diff),
                (
                    "# Deterministic diff checks\n"
                    f"pure_identifier_rename={str(self.is_pure_identifier_rename()).lower()}"
                ),
                "# INVARIANTS.md (numbered source lines)\n" + numbered(invariants),
                "# pytest\n" + pytest_result["output"],
                "# Changed files\n" + "\n\n".join(excerpts),
                "# Callers of changed names\n" + "\n".join(callers),
            ]
        )


def _number_range(lines: list[str], lo: int, hi: int) -> str:
    width = len(str(len(lines) or 1))
    out = []
    for i, line in enumerate(lines[lo:hi], start=lo + 1):
        out.append(f"{i:>{width}}| {line}")
    return "\n".join(out)


def _changed_def_names(diff: str) -> list[str]:
    names: list[str] = []
    for line in diff.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            match = re.search(r"def\s+([A-Za-z_][A-Za-z0-9_]*)", line)
            if match:
                names.append(match.group(1))
    return list(dict.fromkeys(names))


def _code_tokens(line: str) -> list[tuple[int, str]] | None:
    try:
        stream = tokenize.generate_tokens(io.StringIO(line + "\n").readline)
        ignored = {
            token.ENCODING,
            token.ENDMARKER,
            token.INDENT,
            token.DEDENT,
            token.NEWLINE,
            tokenize.NL,
            token.COMMENT,
        }
        return [(item.type, item.string) for item in stream if item.type not in ignored]
    except (IndentationError, tokenize.TokenError):
        return None


def _is_pure_identifier_rename(diff: str) -> bool:
    removed = [line[1:] for line in diff.splitlines() if line.startswith("-") and not line.startswith("---")]
    added = [line[1:] for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++")]
    if not removed or len(removed) != len(added):
        return False

    mapping: dict[str, str] = {}
    reverse: dict[str, str] = {}
    saw_assignment = False
    for before, after in zip(removed, added):
        old_tokens = _code_tokens(before)
        new_tokens = _code_tokens(after)
        if old_tokens is None or new_tokens is None or len(old_tokens) != len(new_tokens):
            return False
        for index, ((old_type, old), (new_type, new)) in enumerate(zip(old_tokens, new_tokens)):
            if old_type != new_type:
                return False
            if old == new:
                continue
            if old_type != token.NAME or keyword.iskeyword(old) or keyword.iskeyword(new):
                return False
            if index and old_tokens[index - 1][1] == ".":
                return False
            if mapping.setdefault(old, new) != new or reverse.setdefault(new, old) != old:
                return False
            if any(kind == token.OP and value == "=" for kind, value in old_tokens[index + 1 :]):
                saw_assignment = True

    if not mapping or not saw_assignment:
        return False
    context_names = {
        value
        for line in diff.splitlines()
        if line.startswith(" ")
        for kind, value in (_code_tokens(line[1:]) or [])
        if kind == token.NAME
    }
    return not any(new in context_names for new in mapping.values())
