#!/usr/bin/env bash
# Recording-safe demo: validates the project locally and replays committed evidence.
# This script does not call an external model API.
set -euo pipefail
cd "$(dirname "$0")/.."

pause() {
  if [[ -t 0 && "${DEMO_NO_PAUSE:-0}" != "1" ]]; then
    read -r -p "Press Enter for the next section..."
  fi
}

show_review() {
  local trace="$1"
  jq -r '
    .events[]
    | select(.kind == "final_review" or .kind == "review")
    | .review
    | "Case: \(.case_id)\nMode: \(.mode)\nVerdict: \(.verdict)\nFindings: \(.findings | length)\nSummary: \(.summary)",
      (.findings[]? |
        "\n[\(.severity | ascii_upcase)] \(.title)\n\(.body)",
        (.citations[] | "  Evidence: \(.path):\(.start_line)-\(.end_line)\n  \(.quote)"))
  ' "$trace"
}

echo "MERGECITE — EVIDENCE-VERIFIED PR REVIEW"
echo "This recording replays committed trajectories from the published evaluation run."
echo "No API key or external network call is used."
echo
pause

echo "== 1. Local verification =="
uv run pytest -q
uv run mergecite gold-check
echo
pause

echo "== 2. Clean rename: approve with zero findings =="
show_review trajectories/example/01-style-rename-agent-156a064ad3.json
echo
pause

echo "== 3. Tax-order defect: baseline compared with verified agent =="
echo "Baseline:"
show_review trajectories/example/02-tax-before-discount-baseline-886b686924.json
echo
echo "Agent:"
show_review trajectories/example/02-tax-before-discount-agent-44a6b7a9e9.json
echo
pause

echo "== 4. Hard case: tests pass, but a public caller is broken =="
show_review trajectories/example/10-signature-drift-agent-c8e9f85ac4.json
echo
pause

echo "== 5. Published 12-case evaluation =="
sed -n '1,30p' results/example/comparison.md
echo
echo "Demo complete. Full JSON and JSONL traces are under trajectories/example/."
