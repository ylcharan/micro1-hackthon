from __future__ import annotations

from mergecite.models import Review


def _blob(review: Review) -> str:
    parts = [review.summary]
    for finding in review.findings:
        parts.append(finding.title)
        parts.append(finding.body)
    return "\n".join(parts).lower()


def defect_hit(review: Review, defect: dict) -> bool:
    blob = _blob(review)
    return any(token.lower() in blob for token in defect.get("match_any", []))


def score_case(review: Review, gold: dict) -> dict:
    defects = gold.get("defects", [])
    hits = [defect["id"] for defect in defects if defect_hit(review, defect)]
    missed = [defect["id"] for defect in defects if defect["id"] not in hits]
    false_positives = []
    for finding in review.findings:
        text = f"{finding.title}\n{finding.body}".lower()
        matched = False
        for defect in defects:
            if any(token.lower() in text for token in defect.get("match_any", [])):
                matched = True
                break
        if not matched:
            false_positives.append(finding.title)
    tp = len(hits)
    fn = len(missed)
    fp = len(false_positives)
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    if precision + recall == 0:
        f1 = 0.0
    else:
        f1 = 2 * precision * recall / (precision + recall)
    verdict_ok = review.verdict == gold.get("expected_verdict")
    cited = sum(1 for finding in review.findings if finding.citations)
    citation_rate = cited / len(review.findings) if review.findings else 1.0
    return {
        "case_id": gold["id"],
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "hits": hits,
        "missed": missed,
        "false_positives": false_positives,
        "verdict": review.verdict,
        "expected_verdict": gold.get("expected_verdict"),
        "verdict_ok": verdict_ok,
        "citation_rate": round(citation_rate, 3),
        "n_findings": len(review.findings),
    }


def aggregate(rows: list[dict]) -> dict:
    tp = sum(row["tp"] for row in rows)
    fp = sum(row["fp"] for row in rows)
    fn = sum(row["fn"] for row in rows)
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = 0.0 if precision + recall == 0 else 2 * precision * recall / (precision + recall)
    return {
        "cases": len(rows),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "micro_precision": round(precision, 3),
        "micro_recall": round(recall, 3),
        "micro_f1": round(f1, 3),
        "mean_f1": round(sum(row["f1"] for row in rows) / len(rows), 3) if rows else 0.0,
        "verdict_accuracy": round(sum(1 for row in rows if row["verdict_ok"]) / len(rows), 3)
        if rows
        else 0.0,
        "mean_citation_rate": round(sum(row["citation_rate"] for row in rows) / len(rows), 3)
        if rows
        else 0.0,
    }
