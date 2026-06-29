from __future__ import annotations

from aiquiz.models import ReferenceMaterial
from tests.conftest import sample_questions


def test_repository_round_trip_quiz(repository):
    quiz_id = repository.create_quiz(
        topic_text="Photosynthesis",
        normalized_topic="Photosynthesis",
        reference=ReferenceMaterial(None, None, "Source", "https://example.test", "Summary", "grounded"),
        questions=sample_questions(),
        grounding_status="grounded",
    )

    quiz = repository.get_quiz(quiz_id)

    assert quiz is not None
    assert quiz.topic.text == "Photosynthesis"
    assert len(quiz.questions) == 5
    assert quiz.questions[0].choices[0].label == "A"


def test_history_and_review_summary(repository):
    quiz_id = repository.create_quiz(
        topic_text="Ancient Rome",
        normalized_topic="Ancient Rome",
        reference=ReferenceMaterial(None, None, "Source", "https://example.test", "Summary", "grounded"),
        questions=sample_questions(),
        grounding_status="grounded",
    )
    quiz = repository.get_quiz(quiz_id)
    score = len(quiz.questions)
    answers = []
    for question in quiz.questions:
        from aiquiz.models import AttemptAnswer

        answers.append(AttemptAnswer(None, None, question.id, question.correct_label, True))

    attempt_id = repository.save_attempt(quiz, answers, score)
    history = repository.list_history()
    review = repository.get_review(attempt_id)

    assert len(history) == 1
    assert history[0].topic_text == "Ancient Rome"
    assert review.score == 5
    assert all(question.explanation for question in review.questions)
