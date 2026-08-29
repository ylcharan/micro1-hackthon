from __future__ import annotations

from mergecite.casepack import apply_mutations, copy_base, fixture_repo, load_suite, unified_diff
from mergecite.tools import Worktree


def test_base_repo_passes(tmp_path):
    dest = tmp_path / "base"
    copy_base(dest)
    result = Worktree(dest, "", []).run_pytest()
    assert result["passed"], result["output"]


def test_every_gold_case_matches_pytest_label(tmp_path):
    for case in load_suite():
        dest = tmp_path / case["id"]
        copy_base(dest)
        apply_mutations(case, dest)
        result = Worktree(dest, "", []).run_pytest()
        should_fail = bool(case.get("tests_should_fail"))
        assert (not result["passed"]) is should_fail, (
            f"{case['id']}: expected tests_should_fail={should_fail}\n{result['output']}"
        )


def test_style_rename_has_a_diff(tmp_path):
    case = next(c for c in load_suite() if c["id"] == "01-style-rename")
    dest = tmp_path / "head"
    copy_base(dest)
    apply_mutations(case, dest)
    diff = unified_diff(fixture_repo(), dest)
    assert "items_total" in diff
    assert case["defects"] == []


def test_signature_drift_breaks_example(tmp_path):
    import sys

    import pytest

    case = next(c for c in load_suite() if c["id"] == "10-signature-drift")
    dest = tmp_path / "head"
    copy_base(dest)
    apply_mutations(case, dest)
    src = str(dest / "src")
    examples = str(dest / "examples")
    sys.path.insert(0, examples)
    sys.path.insert(0, src)
    try:
        import cli_quote

        with pytest.raises(TypeError):
            cli_quote.quote_demo()
    finally:
        sys.path.remove(examples)
        sys.path.remove(src)
        sys.modules.pop("cli_quote", None)
