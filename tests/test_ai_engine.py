"""Unit tests for the Pandas/NumPy/Scikit-learn AI/ML engine."""

from ai_engine.analyzer import AcademicAnalyzer
from ai_engine.recommender import StudyRecommender
from ai_engine.scheduler import StudyScheduler, DAYS_OF_WEEK
from ai_engine.chatbot import StudyAssistantBot


SAMPLE_SUBJECTS = [
    {
        "id": 1,
        "name": "Engineering Mathematics III",
        "code": "MA301",
        "score": 45.0,
        "total_marks": 100.0,
        "previous_score": 55.0,
        "target_score": 80.0,
        "total_topics": 10,
        "completed_topics": ["Laplace Transforms", "Fourier Series"],
        "difficult_topics": ["Partial Differential Equations", "Cauchy Residue Theorem"],
        "all_topics": [
            "Laplace Transforms",
            "Fourier Series",
            "Partial Differential Equations",
            "Cauchy Residue Theorem",
            "Vector Calculus",
        ],
    },
    {
        "id": 2,
        "name": "Database Management Systems",
        "code": "CS305",
        "score": 88.0,
        "total_marks": 100.0,
        "previous_score": 78.0,
        "target_score": 90.0,
        "total_topics": 8,
        "completed_topics": ["ER Modeling", "SQL", "Normalization", "Indexing", "ACID", "Recovery", "Locking"],
        "difficult_topics": [],
        "all_topics": ["ER Modeling", "SQL", "Normalization", "Indexing", "ACID", "Recovery", "Locking", "Query Plan"],
    },
    {
        "id": 3,
        "name": "Operating Systems",
        "code": "CS303",
        "score": 68.0,
        "total_marks": 100.0,
        "previous_score": 66.0,
        "target_score": 80.0,
        "total_topics": 8,
        "completed_topics": ["Threads", "CPU Scheduling", "Deadlocks", "Paging"],
        "difficult_topics": ["Virtual Memory"],
        "all_topics": ["Threads", "CPU Scheduling", "Deadlocks", "Paging", "Virtual Memory"],
    },
]


def test_analyzer_classifies_subjects_and_priority():
    analyzer = AcademicAnalyzer()
    result = analyzer.analyze(SAMPLE_SUBJECTS)

    assert result["summary"]["total_subjects"] == 3
    assert result["summary"]["weak_count"] == 1
    assert result["summary"]["strong_count"] == 1
    assert result["summary"]["average_count"] == 1

    # Highest priority must be the Weak declining subject (Math)
    top_subject = result["subjects"][0]
    assert top_subject["name"] == "Engineering Mathematics III"
    assert top_subject["classification"] == "Weak"
    assert top_subject["trend_delta"] == -10.0


def test_recommender_prioritizes_weak_subjects_and_sums_hours():
    recommender = StudyRecommender()
    bundle = recommender.recommend(SAMPLE_SUBJECTS, daily_target_hours=6.0)

    recs = bundle["recommendations"]
    assert len(recs) == 3
    total_rec_hours = round(sum(r["recommended_daily_hours"] for r in recs), 2)
    assert abs(total_rec_hours - 6.0) <= 0.05

    math_rec = next(r for r in recs if r["subject_name"] == "Engineering Mathematics III")
    dbms_rec = next(r for r in recs if r["subject_name"] == "Database Management Systems")
    assert math_rec["recommended_daily_hours"] > dbms_rec["recommended_daily_hours"]
    assert len(bundle["revision_queue"]) >= 2


def test_scheduler_generates_7_days_with_breaks_and_targets():
    scheduler = StudyScheduler()
    plan = scheduler.generate_weekly_schedule(
        SAMPLE_SUBJECTS,
        daily_target_hours=4.0,
        preferred_study_time="morning",
        learning_style="pomodoro",
    )

    assert len(plan["slots"]) > 10
    days_present = {s["day_of_week"] for s in plan["slots"]}
    assert days_present == set(DAYS_OF_WEEK)
    assert all(s["break_minutes"] == 10 for s in plan["slots"])
    assert all(s["learning_target"] for s in plan["slots"])


def test_chatbot_answers_data_backed_queries():
    bot = StudyAssistantBot()
    user = {"name": "Aarav", "daily_target_hours": 5.0, "preferred_study_time": "evening"}

    ans_hours = bot.answer("How many hours should I study mathematics?", user, SAMPLE_SUBJECTS)
    assert ans_hours["intent"] == "subject_hours"
    assert "Engineering Mathematics III" in ans_hours["reply"]

    ans_rev = bot.answer("Which topics require more revision?", user, SAMPLE_SUBJECTS)
    assert ans_rev["intent"] == "revision_topics"
    assert "Partial Differential Equations" in ans_rev["reply"]

    ans_trend = bot.answer("Am I improving compared to my previous test?", user, SAMPLE_SUBJECTS)
    assert ans_trend["intent"] == "performance_trend"
