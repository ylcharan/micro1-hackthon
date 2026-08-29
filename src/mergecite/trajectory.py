from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class Trajectory:
    def __init__(self, path: Path, *, run_id: str, mode: str, case_id: str) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.events: list[dict[str, Any]] = []
        self.meta = {
            "run_id": run_id,
            "mode": mode,
            "case_id": case_id,
            "started_at": datetime.now(timezone.utc).isoformat(),
        }

    def log(self, kind: str, **payload: Any) -> None:
        event = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "kind": kind,
            **payload,
        }
        self.events.append(event)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, default=str) + "\n")

    def close(self, **extra: Any) -> Path:
        summary = {**self.meta, **extra, "events": self.events}
        json_path = self.path.with_suffix(".json")
        json_path.write_text(json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8")
        return json_path
