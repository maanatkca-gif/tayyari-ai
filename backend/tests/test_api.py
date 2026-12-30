"""End-to-end API tests using FastAPI TestClient."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as tc:
        yield tc


def test_health_and_landing_sample(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    sample = client.get("/api/landing-sample")
    assert sample.status_code == 200
    assert len(sample.json()["options"]) >= 2


def test_today_plan_lesson_news_progress(client: TestClient):
    today = client.get("/api/today")
    assert today.status_code == 200
    data = today.json()
    assert len(data["skills"]) >= 5
    assert len(data["radar"]) >= 1

    skill_id = data["skills"][0]["skill_id"]
    lesson = client.get(f"/api/lessons/{skill_id}")
    assert lesson.status_code == 200
    assert "sections" in lesson.json()["content"]

    plan = client.get("/api/plan")
    assert plan.status_code == 200
    assert len(plan.json()["days"]) >= 1

    news = client.get("/api/news")
    assert news.status_code == 200
    assert len(news.json()) >= 1

    progress = client.get("/api/progress")
    assert progress.status_code == 200
    assert "average_mastery" in progress.json()


def test_quiz_never_leaks_answer_before_submit(client: TestClient):
    quiz = client.post("/api/quizzes", json={"mode": "practice", "count": 2})
    assert quiz.status_code == 200
    q_data = quiz.json()
    assert len(q_data["questions"]) == 2
    for q in q_data["questions"]:
        assert "correct_index" not in q
        assert "explanation" not in q

    first_q = q_data["questions"][0]
    ans = client.post(
        f"/api/quizzes/{q_data['session_id']}/answers",
        json={"question_id": first_q["id"], "answer": "1", "seconds": 12},
    )
    assert ans.status_code == 200
    ans_data = ans.json()
    assert "correct_index" in ans_data
    assert "explanation" in ans_data

    res = client.get(f"/api/quizzes/{q_data['session_id']}/result")
    assert res.status_code == 200
    assert res.json()["answered_count"] == 1
