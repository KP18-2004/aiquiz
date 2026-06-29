from __future__ import annotations


VALID_LABELS = {"A", "B", "C", "D"}


def normalize_topic(topic: str | None) -> str:
    return " ".join((topic or "").split())


def validate_topic(topic: str | None) -> tuple[bool, str, str | None]:
    normalized = normalize_topic(topic)
    if not normalized:
        return False, normalized, "Enter a topic to generate a quiz."
    if len(normalized) < 3:
        return False, normalized, "Enter a clearer topic."
    return True, normalized, None


def collect_answers(form: dict[str, str], question_ids: list[int]) -> tuple[dict[int, str], list[int]]:
    answers: dict[int, str] = {}
    missing: list[int] = []
    for question_id in question_ids:
        label = (form.get(f"q_{question_id}") or "").upper()
        if label not in VALID_LABELS:
            missing.append(question_id)
        else:
            answers[question_id] = label
    return answers, missing
