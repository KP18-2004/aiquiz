from __future__ import annotations

import pytest

from aiquiz.services.quiz_generator import QuizValidationError, validate_generated_questions


def valid_payload():
    return [
        {
            "prompt": f"Question {idx}?",
            "choices": {"A": "One", "B": "Two", "C": "Three", "D": "Four"},
            "correct_label": "A",
            "explanation": "Because it is correct.",
        }
        for idx in range(5)
    ]


def test_validate_generated_questions_accepts_valid_payload():
    questions = validate_generated_questions(valid_payload())

    assert len(questions) == 5
    assert len(questions[0].choices) == 4
    assert questions[0].explanation


def test_validate_generated_questions_requires_five_questions():
    with pytest.raises(QuizValidationError):
        validate_generated_questions(valid_payload()[:4])


def test_validate_generated_questions_rejects_missing_explanations():
    payload = valid_payload()
    payload[0]["explanation"] = ""

    with pytest.raises(QuizValidationError):
        validate_generated_questions(payload)


def test_validate_generated_questions_rejects_duplicate_choices():
    payload = valid_payload()
    payload[0]["choices"]["B"] = "One"

    with pytest.raises(QuizValidationError):
        validate_generated_questions(payload)
