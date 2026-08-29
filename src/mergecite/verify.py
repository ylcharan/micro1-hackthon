from __future__ import annotations

import re

from mergecite.models import Citation, Finding, Review
from mergecite.tools import Worktree

INVARIANTS_PATH = "INVARIANTS.md"
DIFF_PATH = "DIFF"
NUMBERED_PREFIX = re.compile(r"^\s*\d+\|\s?", re.MULTILINE)


def _norm(text: str) -> str:
    text = re.sub(r"(?m)^\s*\d+\.\s*", "", text)
    text = re.sub(r"[`*_]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _strip_numbered_prefixes(text: str) -> str:
    return NUMBERED_PREFIX.sub("", text)


def _relposix(tree: Worktree, rel: str) -> str:
    if rel == DIFF_PATH:
        return DIFF_PATH
    path = tree.resolve(rel)
    return path.relative_to(tree.root.resolve()).as_posix()


def _exact_ranges(text: str, needle: str) -> list[tuple[int, int]]:
    hits: list[tuple[int, int]] = []
    start = 0
    while True:
        idx = text.find(needle, start)
        if idx < 0:
            break
        start_line = text.count("\n", 0, idx) + 1
        last = idx + len(needle) - 1
        end_line = text.count("\n", 0, last) + 1
        hits.append((start_line, end_line))
        start = idx + 1
    return hits


def _read_rel(tree: Worktree, rel: str) -> str | None:
    if rel == DIFF_PATH:
        return tree.diff
    try:
        path = tree.resolve(rel)
    except Exception:
        return None
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def _quote_in_range(text: str, cite: Citation) -> bool:
    lines = text.splitlines()
    if cite.start_line > len(lines) or cite.end_line > len(lines):
        return False
    snippet = "\n".join(lines[cite.start_line - 1 : cite.end_line])
    needle = _norm(cite.quote)
    return bool(needle) and needle in _norm(snippet)


def _search_rels(tree: Worktree, prefer: str | None) -> list[str]:
    rels: list[str] = []
    if prefer:
        rels.append(prefer)
    if DIFF_PATH not in rels:
        rels.append(DIFF_PATH)
    if INVARIANTS_PATH not in rels:
        rels.append(INVARIANTS_PATH)
    for rel in tree.changed:
        if rel not in rels:
            rels.append(rel)
    return rels


def locate_unique_quote(
    tree: Worktree, quote: str, *, prefer: str | None = None
) -> Citation | None:
    needle = quote.strip()
    if not needle:
        return None
    by_file: dict[str, list[tuple[int, int]]] = {}
    for rel in _search_rels(tree, prefer):
        text = _read_rel(tree, rel)
        if text is None:
            continue
        ranges = _exact_ranges(text, needle)
        if ranges:
            by_file[rel] = ranges
    if prefer and prefer in by_file and len(by_file[prefer]) == 1:
        start, end = by_file[prefer][0]
        return Citation(path=prefer, start_line=start, end_line=end, quote=quote)
    if prefer and prefer in by_file and len(by_file[prefer]) > 1:
        return None
    hits = [(rel, start, end) for rel, ranges in by_file.items() for start, end in ranges]
    if len(hits) != 1:
        return None
    rel, start, end = hits[0]
    return Citation(path=rel, start_line=start, end_line=end, quote=quote)


def repair_citation(tree: Worktree, cite: Citation) -> tuple[Citation | None, str | None]:
    if not cite.path.strip():
        return None, "blank path"
    cleaned_quote = _strip_numbered_prefixes(cite.quote)
    cite = cite.model_copy(update={"quote": cleaned_quote})
    needle = _norm(cleaned_quote)
    if not needle:
        return None, "blank quote"
    try:
        rel = _relposix(tree, cite.path)
    except Exception as exc:
        located = locate_unique_quote(tree, cite.quote, prefer=None)
        if located:
            return located, None
        return None, f"bad path {cite.path}: {exc}"
    text = _read_rel(tree, rel)
    if text is None:
        located = locate_unique_quote(tree, cite.quote, prefer=None)
        if located:
            return located, None
        return None, f"missing file {cite.path}"
    if _quote_in_range(text, cite):
        return cite.model_copy(update={"path": rel}), None
    located = locate_unique_quote(tree, cite.quote, prefer=rel)
    if located:
        return located, None
    return None, f"quote not found uniquely: {rel}"


def dual_evidence_ok(tree: Worktree, finding: Finding) -> tuple[bool, str]:
    if not tree.changed:
        return True, "ok"
    rels: list[str] = []
    for cite in finding.citations:
        try:
            rels.append(_relposix(tree, cite.path))
        except Exception:
            rels.append(cite.path.replace("\\", "/"))
    if not any(rel == INVARIANTS_PATH for rel in rels):
        return False, "missing invariant evidence"
    changed = set(tree.changed)
    if not any(rel == DIFF_PATH or (rel in changed and rel != INVARIANTS_PATH) for rel in rels):
        return False, "missing changed-code evidence"
    return True, "ok"


def citation_ok(tree: Worktree, finding: Finding) -> tuple[bool, str]:
    if not finding.citations:
        return False, "no citations"
    repaired: list[Citation] = []
    for cite in finding.citations:
        fixed, err = repair_citation(tree, cite)
        if err or fixed is None:
            return False, err or "citation repair failed"
        repaired.append(fixed)
    finding.citations = repaired
    ok, reason = dual_evidence_ok(tree, finding)
    if not ok:
        return False, reason
    return True, "ok"


def apply_verdict(review: Review) -> Review:
    if not review.findings and review.verdict == "request_changes":
        review.verdict = "approve"
        review.summary = (
            review.summary.rstrip()
            + " All drafted findings were dropped: none had a quote that appears "
            "in the cited working-tree lines."
        )
    elif review.findings and review.verdict == "approve":
        review.verdict = "request_changes"
    return review


def verify_review(tree: Worktree, review: Review) -> Review:
    kept: list[Finding] = []
    dropped: list[Finding] = []
    if tree.is_pure_identifier_rename():
        for finding in review.findings:
            item = finding.model_copy(deep=True)
            item.dropped = True
            item.drop_reason = "deterministic check: pure identifier rename"
            dropped.append(item)
        review.findings = []
        review.dropped_findings = dropped
        return apply_verdict(review)
    for finding in review.findings:
        item = finding.model_copy(deep=True)
        ok, reason = citation_ok(tree, item)
        if ok:
            item.dropped = False
            item.drop_reason = None
            kept.append(item)
        else:
            item.dropped = True
            item.drop_reason = reason
            dropped.append(item)
    review.findings = kept
    review.dropped_findings = dropped
    return apply_verdict(review)
