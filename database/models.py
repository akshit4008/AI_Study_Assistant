"""SQLAlchemy ORM models for the AI-Based Study Assistant."""

import json
from datetime import datetime, date, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from database import db


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _parse_json_list(raw_value):
    """Safely parse a JSON list stored as text."""
    if not raw_value:
        return []
    try:
        parsed = json.loads(raw_value)
        return parsed if isinstance(parsed, list) else []
    except (TypeError, json.JSONDecodeError):
        return []


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    academic_program = db.Column(db.String(120), nullable=False, default="B.Tech Computer Science")
    semester = db.Column(db.String(60), nullable=False, default="Semester 5")
    daily_target_hours = db.Column(db.Float, nullable=False, default=5.0)
    preferred_study_time = db.Column(db.String(30), nullable=False, default="evening")
    learning_style = db.Column(db.String(30), nullable=False, default="balanced")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow_naive)

    subjects = db.relationship("Subject", backref="user", cascade="all, delete-orphan", lazy=True)
    assessments = db.relationship("AssessmentHistory", backref="user", cascade="all, delete-orphan", lazy=True)
    schedule_slots = db.relationship("StudySchedule", backref="user", cascade="all, delete-orphan", lazy=True)
    study_logs = db.relationship("StudyLog", backref="user", cascade="all, delete-orphan", lazy=True)
    chat_messages = db.relationship("ChatMessage", backref="user", cascade="all, delete-orphan", lazy=True)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "academic_program": self.academic_program,
            "semester": self.semester,
            "daily_target_hours": round(float(self.daily_target_hours), 2),
            "preferred_study_time": self.preferred_study_time,
            "learning_style": self.learning_style,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Subject(db.Model):
    __tablename__ = "subjects"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(32), nullable=False, default="")
    score = db.Column(db.Float, nullable=False)
    total_marks = db.Column(db.Float, nullable=False, default=100.0)
    previous_score = db.Column(db.Float, nullable=False, default=0.0)
    target_score = db.Column(db.Float, nullable=False, default=85.0)
    total_topics = db.Column(db.Integer, nullable=False, default=10)
    completed_topics_json = db.Column(db.Text, nullable=False, default="[]")
    difficult_topics_json = db.Column(db.Text, nullable=False, default="[]")
    all_topics_json = db.Column(db.Text, nullable=False, default="[]")
    updated_at = db.Column(db.DateTime, nullable=False, default=_utcnow_naive, onupdate=_utcnow_naive)

    assessments = db.relationship("AssessmentHistory", backref="subject", cascade="all, delete-orphan", lazy=True)
    schedule_slots = db.relationship("StudySchedule", backref="subject", cascade="all, delete-orphan", lazy=True)
    study_logs = db.relationship("StudyLog", backref="subject", cascade="all, delete-orphan", lazy=True)

    @property
    def completed_topics(self) -> list:
        return _parse_json_list(self.completed_topics_json)

    @completed_topics.setter
    def completed_topics(self, value: list) -> None:
        self.completed_topics_json = json.dumps(value or [])

    @property
    def difficult_topics(self) -> list:
        return _parse_json_list(self.difficult_topics_json)

    @difficult_topics.setter
    def difficult_topics(self, value: list) -> None:
        self.difficult_topics_json = json.dumps(value or [])

    @property
    def all_topics(self) -> list:
        topics = _parse_json_list(self.all_topics_json)
        if topics:
            return topics
        merged = []
        for item in self.completed_topics + self.difficult_topics:
            if item not in merged:
                merged.append(item)
        return merged

    @all_topics.setter
    def all_topics(self, value: list) -> None:
        self.all_topics_json = json.dumps(value or [])

    @property
    def percentage(self) -> float:
        if not self.total_marks or self.total_marks <= 0:
            return 0.0
        return round((float(self.score) / float(self.total_marks)) * 100.0, 2)

    @property
    def previous_percentage(self) -> float:
        if not self.total_marks or self.total_marks <= 0:
            return 0.0
        return round((float(self.previous_score) / float(self.total_marks)) * 100.0, 2)

    def to_dict(self) -> dict:
        completed = self.completed_topics
        difficult = self.difficult_topics
        all_list = self.all_topics
        effective_total = max(int(self.total_topics or 0), len(all_list), len(completed), 1)
        pending = [t for t in all_list if t not in completed]
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "code": self.code,
            "score": round(float(self.score), 2),
            "total_marks": round(float(self.total_marks), 2),
            "percentage": self.percentage,
            "previous_score": round(float(self.previous_score), 2),
            "previous_percentage": self.previous_percentage,
            "target_score": round(float(self.target_score), 2),
            "total_topics": effective_total,
            "completed_topics": completed,
            "difficult_topics": difficult,
            "all_topics": all_list,
            "pending_topics": pending,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class AssessmentHistory(db.Model):
    __tablename__ = "assessment_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False, index=True)
    title = db.Column(db.String(140), nullable=False)
    score = db.Column(db.Float, nullable=False)
    total_marks = db.Column(db.Float, nullable=False, default=100.0)
    percentage = db.Column(db.Float, nullable=False)
    recorded_at = db.Column(db.Date, nullable=False, default=date.today)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "subject_id": self.subject_id,
            "subject_name": self.subject.name if self.subject else None,
            "title": self.title,
            "score": round(float(self.score), 2),
            "total_marks": round(float(self.total_marks), 2),
            "percentage": round(float(self.percentage), 2),
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }


class StudySchedule(db.Model):
    __tablename__ = "study_schedule"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False, index=True)
    day_of_week = db.Column(db.String(20), nullable=False)
    slot_order = db.Column(db.Integer, nullable=False, default=1)
    start_time = db.Column(db.String(20), nullable=False)
    end_time = db.Column(db.String(20), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    break_minutes = db.Column(db.Integer, nullable=False, default=10)
    topic = db.Column(db.String(180), nullable=False)
    session_type = db.Column(db.String(30), nullable=False, default="study")
    learning_target = db.Column(db.String(255), nullable=False)
    is_completed = db.Column(db.Boolean, nullable=False, default=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "subject_id": self.subject_id,
            "subject_name": self.subject.name if self.subject else "",
            "subject_code": self.subject.code if self.subject else "",
            "day_of_week": self.day_of_week,
            "slot_order": self.slot_order,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_minutes": self.duration_minutes,
            "break_minutes": self.break_minutes,
            "topic": self.topic,
            "session_type": self.session_type,
            "learning_target": self.learning_target,
            "is_completed": bool(self.is_completed),
        }


class StudyLog(db.Model):
    __tablename__ = "study_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False, index=True)
    topic = db.Column(db.String(180), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    session_type = db.Column(db.String(30), nullable=False, default="study")
    notes = db.Column(db.String(255), nullable=False, default="")
    logged_date = db.Column(db.Date, nullable=False, default=date.today)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow_naive)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "subject_id": self.subject_id,
            "subject_name": self.subject.name if self.subject else "",
            "topic": self.topic,
            "duration_minutes": self.duration_minutes,
            "session_type": self.session_type,
            "notes": self.notes,
            "logged_date": self.logged_date.isoformat() if self.logged_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ChatMessage(db.Model):
    __tablename__ = "chat_messages"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    sender = db.Column(db.String(20), nullable=False)
    message = db.Column(db.Text, nullable=False)
    intent = db.Column(db.String(60), nullable=False, default="general")
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow_naive)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "sender": self.sender,
            "message": self.message,
            "intent": self.intent,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
