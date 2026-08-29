from mergecite.score import defect_hit
from mergecite.models import Finding, Review


def test_tax_keywords_match():
    review = Review(
        verdict="request_changes",
        summary="Tax is applied before discount, breaking the post-discount invariant.",
        findings=[
            Finding(
                severity="high",
                title="tax before discount",
                body="quote the invariant",
                citations=[],
            )
        ],
    )
    defect = {
        "id": "DEF-TAX-ORDER",
        "match_any": ["tax before", "post-discount"],
    }
    assert defect_hit(review, defect)
