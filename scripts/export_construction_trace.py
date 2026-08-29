from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = Path(
    "/Users/vikasy/.cursor/projects/Users-vikasy-projects-placement-micro1-hackthon"
    "/agent-transcripts/e6a8b552-569e-41a2-9183-cb7f90c41255"
    "/e6a8b552-569e-41a2-9183-cb7f90c41255.jsonl"
)
DEST_DIR = ROOT / "trajectories" / "construction"
SESSION = "e6a8b552-569e-41a2-9183-cb7f90c41255"

REDACT = [
    (re.compile(r"/Users/vikasy/projects/nextjs-projects/ai-sdk-rag-starter/\.env"), "[REDACTED_ENV_PATH]"),
    (re.compile(r"/Users/vikasy/projects/langchain/crash-course/\.env"), "[REDACTED_ENV_PATH]"),
    (re.compile(r"/Users/vikasy/projects/nextjs-projects/talent-scout/\.env\.local"), "[REDACTED_ENV_PATH]"),
    (re.compile(r"sk-[A-Za-z0-9_\-]{16,}"), "[REDACTED_API_KEY]"),
]


def redact(text: str) -> str:
    for pat, repl in REDACT:
        text = pat.sub(repl, text)
    return text


def _blocks(message: dict) -> list:
    content = (message or {}).get("content")
    if isinstance(content, list):
        return content
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return []


def main() -> None:
    if not SRC.exists():
        raise SystemExit(f"missing transcript {SRC}")
    DEST_DIR.mkdir(parents=True, exist_ok=True)
    raw_lines = SRC.read_text(encoding="utf-8").splitlines()
    redacted_lines = [redact(line) for line in raw_lines]
    jsonl_path = DEST_DIR / f"cursor-{SESSION}.jsonl"
    jsonl_path.write_text("\n".join(redacted_lines) + "\n", encoding="utf-8")

    md: list[str] = [
        "# Construction trajectory (Cursor)",
        "",
        "Coding agent used to build MergeCite. Product-agent traces are in `trajectories/example/`.",
        "",
        f"- Tool: Cursor agent (this chat)",
        f"- Session: `{SESSION}`",
        f"- Raw events: `{jsonl_path.relative_to(ROOT)}` ({len(redacted_lines)} turns)",
        "- Env file paths and API key material were redacted before commit.",
        "",
    ]
    turn = 0
    for line in redacted_lines:
        event = json.loads(line)
        role = event.get("role") or event.get("type") or "unknown"
        message = event.get("message") or event
        texts = []
        tools = []
        for block in _blocks(message):
            btype = block.get("type")
            if btype == "text" and block.get("text"):
                texts.append(block["text"].strip())
            elif btype == "tool_use":
                name = block.get("name") or "tool"
                desc = (block.get("input") or {}).get("description") or ""
                tools.append(f"`{name}`" + (f" — {desc}" if desc else ""))
        if role != "user" and not texts and not tools:
            continue
        turn += 1
        md.append(f"## Turn {turn} · {role}")
        md.append("")
        if texts:
            body = "\n\n".join(texts)
            if len(body) > 4000:
                body = body[:4000] + "\n\n[truncated in walkthrough; see jsonl]"
            md.append(body)
            md.append("")
        if tools:
            md.append("Tools:")
            for item in tools[:20]:
                md.append(f"- {item}")
            if len(tools) > 20:
                md.append(f"- … {len(tools) - 20} more")
            md.append("")
    (DEST_DIR / "WALKTHROUGH.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (DEST_DIR / "README.md").write_text(
        "\n".join(
            [
                "# Construction agents",
                "",
                "Cursor coding-agent trace for MergeCite.",
                "",
                f"- Walkthrough: `WALKTHROUGH.md`",
                f"- Full jsonl: `cursor-{SESSION}.jsonl`",
                "",
                "Do not mix with `trajectories/example/` (those are MergeCite product runs).",
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(f"wrote {DEST_DIR} ({len(redacted_lines)} events)")


if __name__ == "__main__":
    main()
