from __future__ import annotations

import pytest

from aiquiz.models import AnswerChoice, Question
from aiquiz.services.scoring import ScoringError, score_answers


def questions():
    return [
        Question(
            id=1,
            quiz_id=1,
            position=1,
            prompt="Q1?",
            correct_label="A",
            explanation="A is right.",
            choices=[
                AnswerChoice(1, 1, "A", "A"),
                AnswerChoice(2, 1, "B", "B"),
                AnswerChoice(3, 1, "C", "C"),
                AnswerChoice(4, 1, "D", "D"),
            ],
        ),
        Question(
            id=2,
            quiz_id=1,
            position=2,
            prompt="Q2?",
            correct_label="B",
            explanation="B is right.",
            choices=[
                AnswerChoice(5, 2, "A", "A"),
                AnswerChoice(6, 2, "B", "B"),
                AnswerChoice(7, 2, "C", "C"),
                AnswerChoice(8, 2, "D", "D"),
            ],
        ),
    ]


def test_score_answers_counts_correct_labels():
    score, attempt_answers = score_answers(questions(), {1: "A", 2: "C"})

    assert score == 1
    assert [answer.is_correct for answer in attempt_answers] == [True, False]


def test_score_answers_requires_all_questions():
    with pytest.raises(ScoringError):
        score_answers(questions(), {1: "A"})
