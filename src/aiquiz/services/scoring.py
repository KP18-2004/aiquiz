from __future__ import annotations

from aiquiz.models import AttemptAnswer, Question


class ScoringError(ValueError):
    pass


def score_answers(questions: list[Question], selected: dict[int, str]) -> tuple[int, list[AttemptAnswer]]:
    if len(selected) != len(questions):
        raise ScoringError("Every question needs one selected answer.")

    attempt_answers: list[AttemptAnswer] = []
    score = 0
    for question in questions:
        if question.id is None:
            raise ScoringError("Question must be persisted before scoring.")
        label = selected.get(question.id)
        if label is None:
            raise ScoringError("Every question needs one selected answer.")
        valid_labels = {choice.label for choice in question.choices}
        if label not in valid_labels:
            raise ScoringError("Selected answer is not valid for this question.")
        is_correct = label == question.correct_label
        if is_correct:
            score += 1
        attempt_answers.append(
            AttemptAnswer(
                id=None,
                attempt_id=None,
                question_id=question.id,
                selected_label=label,
                is_correct=is_correct,
            )
        )
    return score, attempt_answers
