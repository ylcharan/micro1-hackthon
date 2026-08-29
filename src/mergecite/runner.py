from __future__ import annotations

import json
import uuid
from pathlib import Path

from mergecite.baseline import run_baseline
from mergecite.casepack import (
    changed_relpaths,
    fixture_repo,
    materialize,
    project_root,
    unified_diff,
)
from mergecite.llm import ChatClient
from mergecite.pipeline import run_agent
from mergecite.tools import Worktree
from mergecite.trajectory import Trajectory


def review_worktree(
    case: dict,
    *,
    mode: str,
    work_root: Path,
    traj_dir: Path,
    client: ChatClient,
) -> dict:
    dest = materialize(case, work_root)
    base = fixture_repo()
    diff = unified_diff(base, dest)
    changed = changed_relpaths(base, dest)
    tree = Worktree(dest, diff, changed)
    run_id = uuid.uuid4().hex[:10]
    traj_path = traj_dir / f"{case['id']}-{mode}-{run_id}.jsonl"
    traj = Trajectory(traj_path, run_id=run_id, mode=mode, case_id=case["id"])
    traj.log("start", pr_summary=case.get("pr_summary"), diff_chars=len(diff), changed=changed)
    if mode == "baseline":
        review = run_baseline(diff, client=client, traj=traj, case_id=case["id"])
    elif mode in {"agent", "draft"}:
        review = run_agent(
            tree,
            client=client,
            traj=traj,
            case_id=case["id"],
            verify=mode == "agent",
            synthesize=mode == "agent",
        )
    else:
        raise ValueError(f"unknown mode {mode}")
    closed = traj.close(verdict=review.verdict, n_findings=len(review.findings))
    return {
        "review": review,
        "worktree": dest,
        "diff": diff,
        "trajectory": closed,
        "tree": tree,
    }


def dump_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")


def default_work_root() -> Path:
    path = project_root() / "eval" / ".worktrees"
    path.mkdir(parents=True, exist_ok=True)
    return path


def default_traj_dir() -> Path:
    path = project_root() / "trajectories"
    path.mkdir(parents=True, exist_ok=True)
    return path
