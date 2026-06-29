from __future__ import annotations


def test_topic_to_ready_quiz_creation(client):
    response = client.post("/quizzes", data={"topic": "Photosynthesis"}, follow_redirects=True)

    assert response.status_code == 200
    assert response.text.count("<fieldset") == 5
    assert "Grounded quiz" in response.text


def test_submitted_attempt_scores_and_persists(client, repository, ready_quiz_id):
    quiz = repository.get_quiz(ready_quiz_id)
    data = {f"q_{question.id}": question.correct_label for question in quiz.questions}

    response = client.post(f"/quizzes/{ready_quiz_id}/submit", data=data, follow_redirects=True)

    assert response.status_code == 200
    assert "5/5 correct" in response.text
    assert len(repository.list_history()) == 1
