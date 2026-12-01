"""Shared route helpers: authentication guard, validation, streak calculation, and context loading."""

from __future__ import annotations

from datetime import date, timedelta
from functools import wraps
from flask import jsonify, session
from database import db
from database.models import User, Subject, AssessmentHistory, StudySchedule, StudyLog


def get_current_user() -> User | None:
    uid = session.get("user_id")
    if not uid:
        return None
    return db.session.get(User, uid)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required. Please log in."}), 401
        return fn(user, *args, **kwargs)

    return wrapper


def parse_topics_input(raw) -> list[str]:
    """Accept either a Python list or comma/newline-separated string and return clean unique topics."""
    if raw is None:
        return []
    if isinstance(raw, list):
        items = [str(x).strip() for x in raw]
    else:
        items = [part.strip() for chunk in str(raw).splitlines() for part in chunk.split(",")]
    seen = set()
    cleaned = []
    for item in items:
        if item and item.lower() not in seen:
            seen.add(item.lower())
            cleaned.append(item)
    return cleaned


def parse_float(value, field_name: str, min_val: float | None = None, max_val: float | None = None) -> tuple[float | None, str | None]:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None, f"{field_name} must be a valid number."
    if min_val is not None and num < min_val:
        return None, f"{field_name} must be at least {min_val}."
    if max_val is not None and num > max_val:
        return None, f"{field_name} cannot exceed {max_val}."
    return num, None


def parse_int(value, field_name: str, min_val: int | None = None, max_val: int | None = None) -> tuple[int | None, str | None]:
    try:
        num = int(value)
    except (TypeError, ValueError):
        return None, f"{field_name} must be a valid integer."
    if min_val is not None and num < min_val:
        return None, f"{field_name} must be at least {min_val}."
    if max_val is not None and num > max_val:
        return None, f"{field_name} cannot exceed {max_val}."
    return num, None


def compute_study_streak(logs: list[StudyLog]) -> int:
    """Count consecutive study days ending today or yesterday."""
    if not logs:
        return 0
    unique_dates = sorted({log.logged_date for log in logs if log.logged_date}, reverse=True)
    if not unique_dates:
        return 0

    today = date.today()
    if unique_dates[0] not in (today, today - timedelta(days=1)):
        return 0

    streak = 0
    cursor = unique_dates[0]
    date_set = set(unique_dates)
    while cursor in date_set:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def load_user_context(user: User) -> dict:
    """Load serialized subjects, assessments, schedule slots, and study logs for a user."""
    subjects = Subject.query.filter_by(user_id=user.id).order_by(Subject.id.asc()).all()
    assessments = (
        AssessmentHistory.query.filter_by(user_id=user.id)
        .order_by(AssessmentHistory.recorded_at.asc(), AssessmentHistory.id.asc())
        .all()
    )
    schedule_slots = (
        StudySchedule.query.filter_by(user_id=user.id)
        .order_by(StudySchedule.id.asc())
        .all()
    )
    logs = (
        StudyLog.query.filter_by(user_id=user.id)
        .order_by(StudyLog.logged_date.desc(), StudyLog.id.desc())
        .all()
    )
    return {
        "user_dict": user.to_dict(),
        "subjects_models": subjects,
        "subjects": [s.to_dict() for s in subjects],
        "assessments": [a.to_dict() for a in assessments],
        "schedule_slots": [sl.to_dict() for sl in schedule_slots],
        "study_logs_models": logs,
        "study_logs": [l.to_dict() for l in logs],
        "streak_days": compute_study_streak(logs),
    }
