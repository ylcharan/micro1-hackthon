from __future__ import annotations

import json

from mergecite.llm import ChatClient, LLMError, parse_json_object
from mergecite.models import Review, load_prompt, parse_review
from mergecite.tools import Worktree
from mergecite.trajectory import Trajectory
from mergecite.verify import apply_verdict, verify_review


def run_agent(
    tree: Worktree,
    *,
    client: ChatClient,
    traj: Trajectory,
    case_id: str,
    verify: bool = True,
    synthesize: bool = True,
) -> Review:
    pack = tree.explore_pack()
    traj.log(
        "tool_pack",
        agent="explorer",
        notes="deterministic explore: diff, INVARIANTS.md, pytest, excerpts, callers",
        pack_chars=len(pack),
        pytest_excerpt=pack[pack.find("# pytest") : pack.find("# pytest") + 1200]
        if "# pytest" in pack
        else "",
    )

    reviewer_prompt = load_prompt("reviewer.md")
    traj.log("agent_instructions", agent="reviewer", instructions=reviewer_prompt)
    messages = [
        {"role": "system", "content": reviewer_prompt},
        {"role": "user", "content": f"Case {case_id}\n\n{pack}"},
    ]
    traj.log("llm_request", agent="reviewer", messages_chars=sum(len(m["content"]) for m in messages))
    raw = client.chat(messages)
    traj.log("llm_response", agent="reviewer", content=raw)
    drafted = parse_review(parse_json_object(raw), mode="draft", case_id=case_id)
    traj.log("draft_review", review=drafted.model_dump())
    if not verify:
        traj.log("verify", agent="verifier", skipped=True)
        return drafted

    verified = verify_review(tree, drafted.model_copy(deep=True))
    traj.log(
        "verify",
        agent="verifier",
        kept=[f.title for f in verified.findings],
        dropped=[
            {"title": f.title, "reason": f.drop_reason} for f in verified.dropped_findings
        ],
        citations=[
            {"title": f.title, "citations": [c.model_dump() for c in f.citations]}
            for f in verified.findings
        ],
    )

    if verified.dropped_findings:
        repair_prompt = load_prompt("repair.md")
        traj.log("agent_instructions", agent="repair", instructions=repair_prompt)
        dropped_payload = [
            {
                "title": f.title,
                "severity": f.severity,
                "body": f.body,
                "test_nodeid": f.test_nodeid,
                "drop_reason": f.drop_reason,
                "citations": [c.model_dump() for c in f.citations],
            }
            for f in verified.dropped_findings
        ]
        repair_messages = [
            {"role": "system", "content": repair_prompt},
            {
                "role": "user",
                "content": (
                    f"Case {case_id}\n\n{pack}\n\n"
                    "Failed findings:\n"
                    f"{json.dumps(dropped_payload, indent=2)}"
                ),
            },
        ]
        traj.log("llm_request", agent="repair", retry=1)
        try:
            repair_raw = client.chat(repair_messages)
            traj.log("llm_response", agent="repair", content=repair_raw)
            retry = parse_review(parse_json_object(repair_raw), mode="repair", case_id=case_id)
        except (LLMError, ValueError) as exc:
            traj.log("verify_retry", agent="repair", error=str(exc))
        else:
            retry_verified = verify_review(tree, retry.model_copy(deep=True))
            merged = verified.model_copy(deep=True)
            titles = {f.title for f in verified.findings}
            extra = [f for f in retry_verified.findings if f.title not in titles]
            merged.findings = list(verified.findings) + extra
            merged.dropped_findings = retry_verified.dropped_findings
            verified = apply_verdict(merged)
            traj.log(
                "verify_retry",
                agent="verifier",
                kept=[f.title for f in verified.findings],
                dropped=[
                    {"title": f.title, "reason": f.drop_reason}
                    for f in verified.dropped_findings
                ],
            )

    if not synthesize:
        traj.log("synthesizer", skipped=True)
        verified.mode = "agent"
        return verified

    synth_prompt = load_prompt("synthesizer.md")
    traj.log("agent_instructions", agent="synthesizer", instructions=synth_prompt)
    synth_messages = [
        {"role": "system", "content": synth_prompt},
        {
            "role": "user",
            "content": verified.model_dump_json(indent=2),
        },
    ]
    traj.log("llm_request", agent="synthesizer")
    synth_raw = client.chat(synth_messages)
    traj.log("llm_response", agent="synthesizer", content=synth_raw)
    final = parse_review(parse_json_object(synth_raw), mode="agent", case_id=case_id)
    # Synthesizer may not copy citations faithfully; re-verify.
    final = verify_review(tree, final)
    if not final.findings and verified.findings:
        final.findings = verified.findings
        final.verdict = verified.verdict
    traj.log("final_review", review=final.model_dump())
    return final
