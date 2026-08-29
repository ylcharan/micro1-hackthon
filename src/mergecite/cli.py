from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from mergecite.casepack import fixture_repo, load_suite, materialize
from mergecite.llm import ChatClient, LLMError
from mergecite.report import write_html, write_markdown
from mergecite.runner import default_traj_dir, default_work_root, dump_json, review_worktree
from mergecite.score import aggregate, score_case
from mergecite.tools import Worktree

app = typer.Typer(add_completion=False, no_args_is_help=True)
console = Console()


def _case_by_id(case_id: str) -> dict:
    for case in load_suite():
        if case["id"] == case_id:
            return case
    raise typer.BadParameter(f"unknown case {case_id}")


@app.command("gold-check")
def gold_check() -> None:
    """Apply every gold mutation and check whether pytest fails as labelled."""
    work = default_work_root() / "gold-check"
    rows = []
    failed = 0
    for case in load_suite():
        dest = materialize(case, work)
        tree = Worktree(dest, "", [])
        result = tree.run_pytest()
        should_fail = bool(case.get("tests_should_fail"))
        did_fail = not result["passed"]
        ok = did_fail is should_fail
        rows.append((case["id"], should_fail, did_fail, ok))
        if not ok:
            failed += 1
            console.print(f"[red]{case['id']}[/red] expected fail={should_fail} got fail={did_fail}")
            console.print(result["output"][-1500:])
    table = Table(title="Gold set pytest labels")
    table.add_column("case")
    table.add_column("should fail")
    table.add_column("did fail")
    table.add_column("ok")
    for case_id, should, did, ok in rows:
        table.add_row(case_id, str(should), str(did), "yes" if ok else "NO")
    console.print(table)
    # base repo must pass
    base_tree = Worktree(fixture_repo(), "", [])
    base = base_tree.run_pytest()
    if not base["passed"]:
        console.print("[red]base fixture tests failed[/red]")
        console.print(base["output"])
        raise typer.Exit(1)
    import os
    import subprocess
    import sys

    drift = work / "10-signature-drift"
    example = subprocess.run(
        [sys.executable, str(drift / "examples" / "cli_quote.py")],
        cwd=drift,
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONPATH": str(drift / "src")},
    )
    if example.returncode == 0:
        console.print("[red]10-signature-drift example ran clean; expected TypeError[/red]")
        raise typer.Exit(1)
    if failed:
        raise typer.Exit(1)
    console.print("[green]gold-check passed[/green]")


@app.command("review")
def review_cmd(
    case_id: str = typer.Option(..., "--case", help="Gold case id, e.g. 02-tax-before-discount"),
    mode: str = typer.Option("agent", "--mode", help="baseline or agent"),
) -> None:
    case = _case_by_id(case_id)
    client = ChatClient()
    try:
        bundle = review_worktree(
            case,
            mode=mode,
            work_root=default_work_root() / "review",
            traj_dir=default_traj_dir(),
            client=client,
        )
    except LLMError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1)
    review = bundle["review"]
    console.rule(f"{mode} · {case_id} · {review.verdict}")
    console.print(review.summary)
    for finding in review.findings:
        console.print(f"\n[bold]{finding.severity}[/bold] {finding.title}")
        console.print(finding.body)
        for cite in finding.citations:
            console.print(f"  cite {cite.path}:{cite.start_line}-{cite.end_line}")
    if review.dropped_findings:
        console.print("\n[dim]Dropped (failed citation check):[/dim]")
        for finding in review.dropped_findings:
            console.print(f"  - {finding.title}: {finding.drop_reason}")
    scored = score_case(review, case)
    console.print(f"\nscore F1={scored['f1']} hits={scored['hits']} missed={scored['missed']}")
    console.print(f"trajectory: {bundle['trajectory']}")


@app.command("eval")
def eval_cmd(
    mode: str = typer.Option(..., "--mode", help="baseline, draft, or agent"),
    out: Path = typer.Option(Path("results/latest"), "--out"),
    only: Optional[str] = typer.Option(None, "--only", help="Run a single case id"),
) -> None:
    cases = load_suite()
    if only:
        cases = [c for c in cases if c["id"] == only]
        if not cases:
            raise typer.BadParameter(f"unknown case {only}")
    client = ChatClient()
    rows = []
    reviews = []
    for case in cases:
        console.print(f"[cyan]{mode}[/cyan] {case['id']}")
        try:
            bundle = review_worktree(
                case,
                mode=mode,
                work_root=default_work_root() / mode,
                traj_dir=default_traj_dir(),
                client=client,
            )
        except LLMError as exc:
            console.print(f"[red]{exc}[/red]")
            raise typer.Exit(1)
        review = bundle["review"]
        row = score_case(review, case)
        row["trajectory"] = str(bundle["trajectory"])
        rows.append(row)
        reviews.append(review.model_dump())
        console.print(f"  F1={row['f1']} missed={row['missed']} fp={row['false_positives']}")
    payload = {
        "mode": mode,
        "model": client.model,
        "cases": rows,
        "totals": aggregate(rows),
        "reviews": reviews,
    }
    out.mkdir(parents=True, exist_ok=True)
    dump_json(out / f"{mode}.json", payload)
    console.print(payload["totals"])
    console.print(f"wrote {out / f'{mode}.json'}")


@app.command("report")
def report_cmd(out: Path = typer.Option(Path("results/latest"), "--out")) -> None:
    baseline = json.loads((out / "baseline.json").read_text(encoding="utf-8"))
    agent = json.loads((out / "agent.json").read_text(encoding="utf-8"))
    draft_path = out / "draft.json"
    draft = json.loads(draft_path.read_text(encoding="utf-8")) if draft_path.exists() else None
    write_markdown(out / "comparison.md", baseline, agent, draft=draft)
    write_html(out / "comparison.html", baseline, agent)
    console.print((out / "comparison.md").read_text(encoding="utf-8"))


@app.command("diff")
def diff_cmd(case_id: str = typer.Option(..., "--case")) -> None:
    """Print the gold PR diff (no LLM)."""
    from mergecite.casepack import unified_diff as udiff

    case = _case_by_id(case_id)
    dest = materialize(case, default_work_root() / "diff")
    console.print(udiff(fixture_repo(), dest))


if __name__ == "__main__":
    app()
