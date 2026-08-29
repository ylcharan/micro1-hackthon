from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LATEST = ROOT / "results" / "latest"
EXAMPLE_RESULTS = ROOT / "results" / "example"
EXAMPLE_TRACES = ROOT / "trajectories" / "example"
MODES = ("baseline.json", "draft.json", "agent.json")


def _copy_mode(name: str) -> dict:
    payload = json.loads((LATEST / name).read_text(encoding="utf-8"))
    for row in payload.get("cases", []):
        src = Path(row["trajectory"])
        if not src.exists():
            raise FileNotFoundError(src)
        dest = EXAMPLE_TRACES / src.name
        shutil.copy2(src, dest)
        jsonl = src.with_suffix(".jsonl")
        if jsonl.exists():
            shutil.copy2(jsonl, EXAMPLE_TRACES / jsonl.name)
        row["trajectory"] = f"trajectories/example/{src.name}"
    return payload


def main() -> None:
    if not (LATEST / "agent.json").exists():
        raise SystemExit("run eval first: make eval")
    EXAMPLE_RESULTS.mkdir(parents=True, exist_ok=True)
    EXAMPLE_TRACES.mkdir(parents=True, exist_ok=True)
    for old in EXAMPLE_TRACES.glob("*"):
        old.unlink()
    for name in MODES:
        payload = _copy_mode(name)
        (EXAMPLE_RESULTS / name).write_text(
            json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8"
        )
    shutil.copy2(LATEST / "comparison.md", EXAMPLE_RESULTS / "comparison.md")
    index = ["# Representative traces (this scoring run)", "", "| File | Mode | Case |", "|---|---|---|"]
    for path in sorted(EXAMPLE_TRACES.glob("*.json")):
        stem = path.stem
        parts = stem.split("-")
        # id-mode-runhash; case ids contain hyphens
        mode = "baseline" if "-baseline-" in stem else "draft" if "-draft-" in stem else "agent"
        case = stem.split(f"-{mode}-")[0]
        index.append(f"| `{path.name}` | {mode} | `{case}` |")
    (EXAMPLE_TRACES / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    print(f"wrote {EXAMPLE_RESULTS}")
    print(f"wrote {EXAMPLE_TRACES} ({len(list(EXAMPLE_TRACES.glob('*.json')))} json traces)")


if __name__ == "__main__":
    main()
