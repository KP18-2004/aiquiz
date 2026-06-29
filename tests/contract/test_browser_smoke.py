from __future__ import annotations


def test_happy_path_from_topic_to_history_review(client):
    generated = client.post("/quizzes", data={"topic": "Photosynthesis"}, follow_redirects=True)
    assert generated.status_code == 200

    import re

    ids = re.findall(r'name="q_(\d+)"', generated.text)
    assert len(set(ids)) == 5
    data = {f"q_{question_id}": "A" for question_id in set(ids)}
    result = client.post("/quizzes/1/submit", data=data, follow_redirects=True)

    assert "5/5 correct" in result.text
    history = client.get("/history")
    assert "Photosynthesis" in history.text
