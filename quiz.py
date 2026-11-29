"""Pure quiz correction helpers — deterministic and easy to unit-test."""
from __future__ import annotations


def evaluate(quiz: dict, answers: dict[str, str]) -> dict:
    """Return a corrected result. answers maps question id -> chosen option index as text."""
    details = []
    score = 0
    for question in quiz["questions"]:
        raw = answers.get(question["id"], "")
        try:
            chosen = int(raw)
        except (TypeError, ValueError):
            chosen = None
        correct = question["answer_index"]
        if chosen is None or chosen < 0 or chosen >= len(question["options"]):
            chosen = None
        is_correct = chosen == correct
        if is_correct:
            score += 1
        details.append({
            "id": question["id"],
            "text": question["text"],
            "options": question["options"],
            "chosen": chosen,
            "correct": correct,
            "is_correct": is_correct,
            "explanation": question["explanation"],
            "source_ref": question.get("source_ref", ""),
            "unit_id": question.get("unit_id"),
        })
    total = len(quiz["questions"])
    return {
        "quiz_id": quiz["id"],
        "subject_id": quiz["subject_id"],
        "title": quiz["title"],
        "score": score,
        "total": total,
        "percent": round(score * 100 / total) if total else 0,
        "details": details,
    }


def weak_units(result: dict, limit: int = 3) -> list[str]:
    """Units with the most wrong answers, ordered by frequency."""
    counts: dict[str, int] = {}
    for item in result["details"]:
        if item["is_correct"] or not item["unit_id"]:
            continue
        counts[item["unit_id"]] = counts.get(item["unit_id"], 0) + 1
    return [unit for unit, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]]
