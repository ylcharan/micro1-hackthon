from mergecite.models import Citation, Finding, Review, parse_review
from mergecite.score import score_case
from mergecite.verify import verify_review
from mergecite.tools import ToolError, Worktree
from mergecite.casepack import (
    apply_mutations,
    changed_relpaths,
    copy_base,
    fixture_repo,
    load_suite,
    unified_diff,
)
import pytest


def test_quote_must_appear_in_cited_lines(tmp_path):
    dest = tmp_path / "repo"
    copy_base(dest)
    tree = Worktree(dest, "", [])
    review = Review(
        verdict="request_changes",
        summary="tax order is wrong",
        findings=[
            Finding(
                severity="high",
                title="tax before discount",
                body="violates tax after discount",
                citations=[
                    Citation(
                        path="INVARIANTS.md",
                        start_line=6,
                        end_line=7,
                        quote="Tax is computed on the post-discount subtotal.",
                    )
                ],
            )
        ],
    )
    kept = verify_review(tree, review)
    assert len(kept.findings) == 1


def test_invented_quote_is_dropped(tmp_path):
    dest = tmp_path / "repo"
    copy_base(dest)
    tree = Worktree(dest, "", [])
    review = Review(
        verdict="request_changes",
        summary="nits",
        findings=[
            Finding(
                severity="low",
                title="rename please",
                body="style",
                citations=[
                    Citation(
                        path="INVARIANTS.md",
                        start_line=1,
                        end_line=2,
                        quote="this quote is not in the file at all",
                    )
                ],
            )
        ],
    )
    kept = verify_review(tree, review)
    assert kept.findings == []
    assert kept.dropped_findings[0].drop_reason.startswith("quote not")
    assert kept.verdict == "approve"


def test_repairs_wrong_line_range_for_unique_quote(tmp_path):
    dest = tmp_path / "repo"
    copy_base(dest)
    tree = Worktree(dest, "", [])
    kept = verify_review(
        tree,
        Review(
            verdict="request_changes",
            summary="tax order",
            findings=[
                Finding(
                    severity="high",
                    title="tax before discount",
                    body="violates tax after discount",
                    citations=[
                        Citation(
                            path="INVARIANTS.md",
                            start_line=1,
                            end_line=1,
                            quote="Tax is computed on the post-discount subtotal.",
                        )
                    ],
                )
            ],
        ),
    )
    assert len(kept.findings) == 1
    cite = kept.findings[0].citations[0]
    assert cite.path == "INVARIANTS.md"
    assert cite.start_line == 6
    assert cite.end_line == 6


def test_ambiguous_exact_quote_is_not_repaired(tmp_path):
    dest = tmp_path / "repo"
    dest.mkdir()
    (dest / "INVARIANTS.md").write_text("repeat me\nrepeat me\n", encoding="utf-8")
    tree = Worktree(dest, "", [])
    kept = verify_review(
        tree,
        Review(
            verdict="request_changes",
            summary="dup",
            findings=[
                Finding(
                    severity="low",
                    title="dup",
                    body="dup",
                    citations=[
                        Citation(path="INVARIANTS.md", start_line=9, end_line=9, quote="repeat me")
                    ],
                )
            ],
        ),
    )
    assert kept.findings == []
    assert "uniquely" in kept.dropped_findings[0].drop_reason


def test_requires_changed_code_and_invariant(tmp_path):
    dest = tmp_path / "repo"
    copy_base(dest)
    changed = ["src/checkoutcore/checkout.py"]
    tree = Worktree(dest, "", changed)
    inv = Citation(
        path="INVARIANTS.md",
        start_line=6,
        end_line=6,
        quote="Tax is computed on the post-discount subtotal.",
    )
    code = Citation(
        path="src/checkoutcore/checkout.py",
        start_line=45,
        end_line=45,
        quote='raise CheckoutError("cart is empty")',
    )
    only_inv = verify_review(
        tree,
        Review(
            verdict="request_changes",
            summary="tax",
            findings=[
                Finding(severity="high", title="tax", body="tax", citations=[inv])
            ],
        ),
    )
    assert only_inv.findings == []
    assert only_inv.dropped_findings[0].drop_reason == "missing changed-code evidence"
    only_code = verify_review(
        tree,
        Review(
            verdict="request_changes",
            summary="tax",
            findings=[
                Finding(severity="high", title="code", body="code", citations=[code])
            ],
        ),
    )
    assert only_code.findings == []
    assert only_code.dropped_findings[0].drop_reason == "missing invariant evidence"
    both = verify_review(
        tree,
        Review(
            verdict="request_changes",
            summary="tax",
            findings=[
                Finding(severity="high", title="tax", body="tax", citations=[code, inv])
            ],
        ),
    )
    assert len(both.findings) == 1


def test_explore_pack_numbers_invariants(tmp_path):
    dest = tmp_path / "repo"
    copy_base(dest)
    tree = Worktree(dest, "", ["src/checkoutcore/checkout.py"])
    pack = tree.explore_pack()
    assert "# INVARIANTS.md" in pack
    assert "| 1. **Tax after discount.**" in pack


def test_markdown_in_invariant_does_not_break_exact_evidence(tmp_path):
    dest = tmp_path / "repo"
    copy_base(dest)
    tree = Worktree(dest, "", ["src/checkoutcore/payment.py"])
    review = Review(
        verdict="request_changes",
        summary="provider errors are swallowed",
        findings=[
            Finding(
                severity="critical",
                title="payment errors",
                body="provider errors must surface",
                citations=[
                    Citation(
                        path="src/checkoutcore/payment.py",
                        start_line=47,
                        end_line=47,
                        quote="def capture(self, amount: Money, idempotency_key: str) -> Charge:",
                    ),
                    Citation(
                        path="INVARIANTS.md",
                        start_line=22,
                        end_line=23,
                        quote=(
                            "Payment errors surface. Provider exceptions must propagate. "
                            "Do not swallow them or turn them into a successful charge."
                        ),
                    ),
                ],
            )
        ],
    )
    assert len(verify_review(tree, review).findings) == 1


def test_numbered_display_prefixes_are_removed_from_quotes(tmp_path):
    dest = tmp_path / "repo"
    copy_base(dest)
    tree = Worktree(dest, "", ["src/checkoutcore/payment.py"])
    review = Review(
        verdict="request_changes",
        summary="provider errors",
        findings=[
            Finding(
                severity="critical",
                title="payment errors",
                body="provider errors must surface",
                citations=[
                    Citation(
                        path="src/checkoutcore/payment.py",
                        start_line=47,
                        end_line=47,
                        quote="47|     def capture(self, amount: Money, idempotency_key: str) -> Charge:",
                    ),
                    Citation(
                        path="INVARIANTS.md",
                        start_line=22,
                        end_line=23,
                        quote=(
                            "22| 7. **Payment errors surface.** Provider exceptions must propagate. Do not\n"
                            "23|    swallow them or turn them into a successful charge."
                        ),
                    ),
                ],
            )
        ],
    )
    kept = verify_review(tree, review)
    assert len(kept.findings) == 1
    assert not kept.findings[0].citations[1].quote.startswith("22|")


def test_numbered_diff_is_citable_evidence(tmp_path):
    dest = tmp_path / "repo"
    copy_base(dest)
    diff = "--- a/example.py\n+++ b/example.py\n@@ -1 +1 @@\n-guard()\n+pass\n"
    tree = Worktree(dest, diff, ["example.py"])
    review = Review(
        verdict="request_changes",
        summary="guard removed",
        findings=[
            Finding(
                severity="high",
                title="guard removed",
                body="the diff removes the guard",
                citations=[
                    Citation(path="DIFF", start_line=4, end_line=4, quote="-guard()"),
                    Citation(
                        path="INVARIANTS.md",
                        start_line=6,
                        end_line=7,
                        quote="Tax is computed on the post-discount subtotal.",
                    ),
                ],
            )
        ],
    )
    kept = verify_review(tree, review)
    assert len(kept.findings) == 1
    assert kept.findings[0].citations[0].path == "DIFF"


def test_pure_identifier_rename_is_dropped_deterministically(tmp_path):
    case = next(c for c in load_suite() if c["id"] == "01-style-rename")
    dest = tmp_path / "head"
    copy_base(dest)
    apply_mutations(case, dest)
    diff = unified_diff(fixture_repo(), dest)
    tree = Worktree(dest, diff, changed_relpaths(fixture_repo(), dest))
    assert tree.is_pure_identifier_rename()
    review = Review(
        verdict="request_changes",
        summary="invented tax bug",
        findings=[
            Finding(
                severity="critical",
                title="invented tax bug",
                body="unsupported",
                citations=[],
            )
        ],
    )
    kept = verify_review(tree, review)
    assert kept.verdict == "approve"
    assert kept.findings == []
    assert kept.dropped_findings[0].drop_reason.endswith("pure identifier rename")


def _dropped_review(tree, *, path, quote, start_line=1, end_line=1):
    return verify_review(
        tree,
        Review(
            verdict="request_changes",
            summary="nits",
            findings=[
                Finding(
                    severity="low",
                    title="blank or escaped cite",
                    body="should drop",
                    citations=[
                        Citation(path=path, start_line=start_line, end_line=end_line, quote=quote)
                    ],
                )
            ],
        ),
    )


def test_blank_quote_is_dropped(tmp_path):
    dest = tmp_path / "repo"
    copy_base(dest)
    tree = Worktree(dest, "", [])
    kept = _dropped_review(tree, path="INVARIANTS.md", quote="")
    assert kept.findings == []
    assert kept.dropped_findings[0].drop_reason == "blank quote"


def test_whitespace_quote_is_dropped(tmp_path):
    dest = tmp_path / "repo"
    copy_base(dest)
    tree = Worktree(dest, "", [])
    kept = _dropped_review(tree, path="INVARIANTS.md", quote="   \n\t")
    assert kept.findings == []
    assert kept.dropped_findings[0].drop_reason == "blank quote"


def test_resolve_rejects_sibling_prefix(tmp_path):
    repo = tmp_path / "repo"
    copy_base(repo)
    sibling = tmp_path / "repo_evil"
    sibling.mkdir()
    (sibling / "secret.py").write_text("leaked = True\n", encoding="utf-8")
    tree = Worktree(repo, "", [])
    with pytest.raises(ToolError, match="escapes"):
        tree.resolve("../repo_evil/secret.py")


def test_sibling_prefix_citation_is_dropped(tmp_path):
    repo = tmp_path / "repo"
    copy_base(repo)
    sibling = tmp_path / "repo_evil"
    sibling.mkdir()
    (sibling / "secret.py").write_text("leaked = True\n", encoding="utf-8")
    tree = Worktree(repo, "", [])
    kept = _dropped_review(
        tree,
        path="../repo_evil/secret.py",
        quote="leaked = True",
    )
    assert kept.findings == []
    assert "bad path" in kept.dropped_findings[0].drop_reason


def test_empty_gold_penalises_false_positives():
    gold = {"id": "01-style-rename", "expected_verdict": "approve", "defects": []}
    noisy = Review(
        verdict="request_changes",
        summary="many nits",
        findings=[
            Finding(severity="low", title="rename is unclear", body="style nit", citations=[])
        ],
    )
    quiet = Review(verdict="approve", summary="pure rename", findings=[])
    assert score_case(noisy, gold)["f1"] == 0.0
    assert score_case(quiet, gold)["f1"] == 1.0


def test_parse_review_coerces_fail_verdict():
    review = parse_review({"verdict": "fail", "summary": "x", "findings": []})
    assert review.verdict == "request_changes"
