from __future__ import annotations

from mergecite.llm import ChatClient, parse_json_object
from mergecite.models import Review, load_prompt, parse_review
from mergecite.trajectory import Trajectory


def run_baseline(diff: str, *, client: ChatClient, traj: Trajectory, case_id: str) -> Review:
    prompt = load_prompt("baseline.md")
    traj.log("agent_instructions", agent="baseline", instructions=prompt)
    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": f"Case {case_id}\n\nUnified diff:\n{diff}"},
    ]
    traj.log("llm_request", agent="baseline", messages=messages)
    raw = client.chat(messages)
    traj.log("llm_response", agent="baseline", content=raw)
    data = parse_json_object(raw)
    review = parse_review(data, mode="baseline", case_id=case_id)
    traj.log("review", review=review.model_dump())
    return review
