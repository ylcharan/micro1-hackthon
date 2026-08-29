from __future__ import annotations

import html
import json
from pathlib import Path

from mergecite.score import aggregate


def write_markdown(path: Path, baseline: dict, agent: dict, draft: dict | None = None) -> None:
    b = aggregate(baseline["cases"])
    a = aggregate(agent["cases"])
    d = aggregate(draft["cases"]) if draft else None
    draft_col = " | Draft (tools, no verify)" if d else ""
    draft_sep = " |---:" if d else ""
    lines = [
        "# MergeCite evaluation",
        "",
        "Primary metric: **defect F1** on 12 gold pull requests (same cases, same model).",
        "",
        f"| Metric | Simple baseline (diff-only prompt){draft_col} | Agent (explore + verify) | Change vs baseline |",
        f"|---|---:{draft_sep}|---:|---:|",
    ]
    def _row(label: str, key: str) -> str:
        delta = f"{a[key] - b[key]:+.3f}"
        mid = f" | {d[key]:.3f}" if d else ""
        return f"| {label} | {b[key]:.3f}{mid} | {a[key]:.3f} | {delta} |"

    lines.extend(
        [
            _row("Micro F1", "micro_f1"),
            _row("Micro precision", "micro_precision"),
            _row("Micro recall", "micro_recall"),
            _row("Mean per-case F1", "mean_f1"),
            _row("Verdict accuracy", "verdict_accuracy"),
            _row("Mean citation rate", "mean_citation_rate"),
            "",
            "## Per case",
            "",
        ]
    )
    if d:
        lines.append(
            "| Case | Baseline F1 | Draft F1 | Agent F1 | Baseline misses | Agent misses |"
        )
        lines.append("|---|---:|---:|---:|---|---|")
    else:
        lines.append("| Case | Baseline F1 | Agent F1 | Baseline misses | Agent misses |")
        lines.append("|---|---:|---:|---|---|")
    by_id_a = {row["case_id"]: row for row in agent["cases"]}
    by_id_d = {row["case_id"]: row for row in draft["cases"]} if draft else {}
    for row in baseline["cases"]:
        other = by_id_a[row["case_id"]]
        if d:
            mid = by_id_d[row["case_id"]]
            lines.append(
                f"| `{row['case_id']}` | {row['f1']:.3f} | {mid['f1']:.3f} | {other['f1']:.3f} | "
                f"{', '.join(row['missed']) or '—'} | {', '.join(other['missed']) or '—'} |"
            )
        else:
            lines.append(
                f"| `{row['case_id']}` | {row['f1']:.3f} | {other['f1']:.3f} | "
                f"{', '.join(row['missed']) or '—'} | {', '.join(other['missed']) or '—'} |"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_html(path: Path, baseline: dict, agent: dict) -> None:
    md_like = path.with_suffix(".md")
    if md_like.exists():
        body = html.escape(md_like.read_text(encoding="utf-8"))
    else:
        body = html.escape(json.dumps({"baseline": baseline["totals"], "agent": agent["totals"]}, indent=2))
    path.write_text(
        "<!doctype html><meta charset='utf-8'><title>MergeCite eval</title>"
        "<body style='font-family:ui-monospace,monospace;max-width:960px;margin:40px auto;white-space:pre-wrap'>"
        f"{body}</body>",
        encoding="utf-8",
    )
