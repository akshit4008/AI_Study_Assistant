"""End-to-end Flask API integration tests."""

import pytest
from app import create_app
from database import db


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_study.db"
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file.as_posix()}",
        "SECRET_KEY": "test-secret",
    })
    with app.app_context():
        db.create_all()
    with app.test_client() as c:
        yield c


def test_auth_demo_login_and_dashboard_flow(client):
    res = client.post("/api/auth/demo-login")
    assert res.status_code == 200
    assert res.get_json()["user"]["email"] == "aarav.sharma@btech.edu"

    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    kpis = dash.get_json()["kpis"]
    assert kpis["total_subjects"] == 6
    assert kpis["streak_days"] >= 1


def test_register_crud_schedule_progress_and_chat(client):
    # 1. Register new student
    reg = client.post("/api/auth/register", json={
        "name": "Riya Patel",
        "email": "riya@btech.edu",
        "password": "Password123",
        "load_sample": False,
    })
    assert reg.status_code == 201

    # 2. Validation check on invalid score
    bad_subj = client.post("/api/subjects", json={
        "name": "Discrete Math",
        "score": 120,
        "total_marks": 100,
    })
    assert bad_subj.status_code == 400

    # 3. Create two subjects
    s1 = client.post("/api/subjects", json={
        "name": "Discrete Mathematics",
        "code": "MA201",
        "score": 44,
        "total_marks": 100,
        "previous_score": 50,
        "total_topics": 8,
        "completed_topics": "Sets, Logic",
        "difficult_topics": "Graph Theory, Recurrence",
    })
    assert s1.status_code == 201
    s1_id = s1.get_json()["subject"]["id"]

    s2 = client.post("/api/subjects", json={
        "name": "Python Programming",
        "code": "CS201",
        "score": 88,
        "total_marks": 100,
        "previous_score": 80,
        "total_topics": 6,
        "completed_topics": "Functions, OOP, File I/O, Decorators, Testing",
        "difficult_topics": "",
    })
    assert s2.status_code == 201

    # 4. Record new assessment
    assess = client.post("/api/assessments", json={
        "subject_id": s1_id,
        "title": "Quiz 2",
        "score": 52,
        "total_marks": 100,
    })
    assert assess.status_code == 201

    # 5. Generate dynamic schedule
    sched = client.post("/api/schedule/generate", json={
        "daily_target_hours": 4.5,
        "preferred_study_time": "morning",
        "learning_style": "pomodoro",
    })
    assert sched.status_code == 200
    slots = sched.get_json()["slots"]
    assert len(slots) >= 7

    # Toggle first slot complete
    toggled = client.post(f"/api/schedule/{slots[0]['id']}/toggle", json={"log_activity": True})
    assert toggled.status_code == 200
    assert toggled.get_json()["slot"]["is_completed"] is True

    # 6. Log study activity & check progress report
    log_res = client.post("/api/progress/logs", json={
        "subject_id": s1_id,
        "topic": "Graph Theory",
        "duration_minutes": 60,
        "session_type": "revision",
        "notes": "Revised Euler & Hamiltonian paths",
    })
    assert log_res.status_code == 201

    prog = client.get("/api/progress")
    assert prog.status_code == 200
    assert prog.get_json()["streak_days"] >= 1

    # 7. AI Chat query
    chat = client.post("/api/chat", json={"message": "Which subject should I study today?"})
    assert chat.status_code == 200
    assert "Discrete Mathematics" in chat.get_json()["assistant_message"]["message"]
