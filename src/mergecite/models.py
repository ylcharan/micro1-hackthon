from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class Citation(BaseModel):
    path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    quote: str

    def model_post_init(self, _context) -> None:
        if self.end_line < self.start_line:
            raise ValueError("end_line must be >= start_line")


class Finding(BaseModel):
    severity: Literal["low", "medium", "high", "critical"]
    title: str
    body: str
    citations: list[Citation] = Field(default_factory=list)
    test_nodeid: str | None = None
    dropped: bool = False
    drop_reason: str | None = None


class Review(BaseModel):
    verdict: Literal["approve", "comment", "request_changes"]
    summary: str
    findings: list[Finding] = Field(default_factory=list)
    dropped_findings: list[Finding] = Field(default_factory=list)
    mode: str = "unknown"
    case_id: str | None = None


_VERDICTS = {
    "approve": "approve",
    "approved": "approve",
    "lgtm": "approve",
    "comment": "comment",
    "comments": "comment",
    "request_changes": "request_changes",
    "request_change": "request_changes",
    "changes_requested": "request_changes",
    "fail": "request_changes",
    "failed": "request_changes",
    "reject": "request_changes",
    "rejected": "request_changes",
}

_SEVERITIES = {
    "low": "low",
    "medium": "medium",
    "high": "high",
    "critical": "critical",
    "info": "low",
    "warning": "medium",
    "error": "high",
}


def parse_review(data: dict, **extra) -> Review:
    payload = {**data, **extra}
    raw_verdict = str(payload.get("verdict") or "comment").strip().lower().replace(" ", "_").replace("-", "_")
    payload["verdict"] = _VERDICTS.get(raw_verdict, "request_changes")
    payload["summary"] = str(payload.get("summary") or "")
    findings = []
    for item in payload.get("findings") or []:
        if not isinstance(item, dict):
            continue
        sev = str(item.get("severity") or "medium").strip().lower()
        citations = []
        for cite in item.get("citations") or []:
            if not isinstance(cite, dict):
                continue
            try:
                start = max(1, int(cite.get("start_line") or 1))
                end = max(start, int(cite.get("end_line") or start))
            except (TypeError, ValueError):
                continue
            citations.append(
                {
                    "path": str(cite.get("path") or ""),
                    "start_line": start,
                    "end_line": end,
                    "quote": str(cite.get("quote") or ""),
                }
            )
        findings.append(
            {
                "severity": _SEVERITIES.get(sev, "medium"),
                "title": str(item.get("title") or ""),
                "body": str(item.get("body") or ""),
                "citations": citations,
                "test_nodeid": item.get("test_nodeid"),
            }
        )
    payload["findings"] = findings
    return Review.model_validate(payload)


def numbered(text: str) -> str:
    lines = text.splitlines()
    width = len(str(len(lines) or 1))
    return "\n".join(f"{i:>{width}}| {line}" for i, line in enumerate(lines, start=1))


def load_prompt(name: str, root: Path | None = None) -> str:
    base = root or Path(__file__).resolve().parents[2] / "agents"
    return (base / name).read_text(encoding="utf-8")
