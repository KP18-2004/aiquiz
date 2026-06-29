from __future__ import annotations


def test_get_home_displays_topic_form(client):
    response = client.get("/")

    assert response.status_code == 200
    assert 'name="topic"' in response.text
    assert "Past quizzes" in response.text


def test_post_quizzes_rejects_empty_topic(client):
    response = client.post("/quizzes", data={"topic": ""})

    assert response.status_code == 400
    assert "Enter a topic" in response.text


def test_post_quizzes_creates_quiz_and_get_quiz_displays_questions(client):
    response = client.post("/quizzes", data={"topic": "Photosynthesis"}, follow_redirects=True)

    assert response.status_code == 200
    assert "Photosynthesis" in response.text
    assert response.text.count('type="radio"') == 20


def test_submit_requires_every_answer(client, ready_quiz_id):
    response = client.post(f"/quizzes/{ready_quiz_id}/submit", data={})

    assert response.status_code == 400
    assert "Answer every question" in response.text


def test_submit_success_displays_score_and_explanations(client, repository, ready_quiz_id):
    quiz = repository.get_quiz(ready_quiz_id)
    data = {f"q_{question.id}": question.correct_label for question in quiz.questions}

    response = client.post(f"/quizzes/{ready_quiz_id}/submit", data=data, follow_redirects=True)

    assert response.status_code == 200
    assert "5/5 correct" in response.text
    assert "Explanation 1." in response.text


def test_history_routes(client, repository, ready_quiz_id):
    quiz = repository.get_quiz(ready_quiz_id)
    data = {f"q_{question.id}": question.correct_label for question in quiz.questions}
    client.post(f"/quizzes/{ready_quiz_id}/submit", data=data)

    history = client.get("/history")
    assert history.status_code == 200
    assert "Photosynthesis" in history.text

    attempt_id = repository.list_history()[0].attempt_id
    review = client.get(f"/history/{attempt_id}")
    assert review.status_code == 200
    assert "Correct answer" in review.text


def test_result_page_renders_explanations_for_every_question(client, repository, ready_quiz_id):
    quiz = repository.get_quiz(ready_quiz_id)
    data = {f"q_{question.id}": question.correct_label for question in quiz.questions}

    response = client.post(f"/quizzes/{ready_quiz_id}/submit", data=data, follow_redirects=True)

    assert response.text.count('class="explanation"') == 5
