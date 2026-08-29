from __future__ import annotations

import json
import shutil
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache"}
TEXT_SUFFIXES = {".py", ".md", ".toml", ".txt", ".json", ".yml", ".yaml"}


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def fixture_repo() -> Path:
    return project_root() / "fixtures" / "repo"


def cases_dir() -> Path:
    return project_root() / "eval" / "cases"


def load_case(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_suite(suite: Path | None = None) -> list[dict]:
    folder = suite or cases_dir()
    paths = sorted(folder.glob("*.json"))
    return [load_case(path) for path in paths]


def iter_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        files.append(path)
    return sorted(files)


def apply_mutations(case: dict, dest: Path) -> None:
    for mutation in case.get("mutations", []):
        path = dest / mutation["file"]
        text = path.read_text(encoding="utf-8")
        old = mutation["old"]
        if old not in text:
            raise ValueError(f"{case['id']}: mutation text not found in {mutation['file']}")
        path.write_text(text.replace(old, mutation["new"], 1), encoding="utf-8")
    for rel, content in case.get("add_files", {}).items():
        path = dest / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def copy_base(dest: Path, base: Path | None = None) -> None:
    src = base or fixture_repo()
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(*SKIP_DIRS))


def unified_diff(base: Path, head: Path) -> str:
    chunks: list[str] = []
    base_files = {p.relative_to(base): p for p in iter_files(base)}
    head_files = {p.relative_to(head): p for p in iter_files(head)}
    for rel in sorted(set(base_files) | set(head_files)):
        if rel.suffix.lower() not in TEXT_SUFFIXES and rel.name not in {"INVARIANTS.md"}:
            if rel.suffix.lower() not in TEXT_SUFFIXES:
                continue
        left = base_files.get(rel)
        right = head_files.get(rel)
        left_text = left.read_text(encoding="utf-8") if left else ""
        right_text = right.read_text(encoding="utf-8") if right else ""
        if left_text == right_text:
            continue
        import difflib

        diff = difflib.unified_diff(
            left_text.splitlines(keepends=True),
            right_text.splitlines(keepends=True),
            fromfile=f"a/{rel.as_posix()}",
            tofile=f"b/{rel.as_posix()}",
        )
        chunks.append("".join(diff))
    return "\n".join(chunks).rstrip() + "\n"


def changed_relpaths(base: Path, head: Path) -> list[str]:
    changed: list[str] = []
    base_files = {p.relative_to(base): p for p in iter_files(base)}
    head_files = {p.relative_to(head): p for p in iter_files(head)}
    for rel in sorted(set(base_files) | set(head_files)):
        left = base_files.get(rel)
        right = head_files.get(rel)
        left_text = left.read_text(encoding="utf-8") if left else ""
        right_text = right.read_text(encoding="utf-8") if right else ""
        if left_text != right_text:
            changed.append(rel.as_posix())
    return changed


def materialize(case: dict, work_root: Path) -> Path:
    dest = work_root / case["id"]
    copy_base(dest)
    apply_mutations(case, dest)
    return dest
