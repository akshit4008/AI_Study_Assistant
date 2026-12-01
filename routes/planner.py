"""AI Recommendations and Personalized Weekly Study Schedule routes."""

from datetime import date
from flask import Blueprint, jsonify, request
from database import db
from database.models import User, Subject, StudySchedule, StudyLog
from ai_engine.recommender import StudyRecommender
from ai_engine.scheduler import StudyScheduler, DAYS_OF_WEEK
from routes.helpers import login_required, load_user_context, parse_float, parse_int

planner_bp = Blueprint("planner", __name__)
recommender = StudyRecommender()
scheduler = StudyScheduler()

VALID_SESSION_TYPES = {"study", "revision", "practice"}


@planner_bp.get("/recommendations")
@login_required
def get_recommendations(user: User):
    ctx = load_user_context(user)
    bundle = recommender.recommend(
        subjects=ctx["subjects"],
        daily_target_hours=user.daily_target_hours,
        assessments=ctx["assessments"],
        study_logs=ctx["study_logs"],
    )
    return jsonify(bundle), 200


def _build_schedule_response(user: User, slots_models: list[StudySchedule]) -> dict:
    days = {day: [] for day in DAYS_OF_WEEK}
    daily_targets = {}
    for slot in slots_models:
        d = slot.to_dict()
        if d["day_of_week"] in days:
            days[d["day_of_week"]].append(d)

    for day in DAYS_OF_WEEK:
        day_slots = sorted(days[day], key=lambda x: x["slot_order"])
        days[day] = day_slots
        total_mins = sum(s["duration_minutes"] for s in day_slots)
        completed_mins = sum(s["duration_minutes"] for s in day_slots if s["is_completed"])
        focus = ", ".join(dict.fromkeys(s["subject_name"] for s in day_slots)) or "Rest / Light Review"
        daily_targets[day] = {
            "total_minutes": total_mins,
            "completed_minutes": completed_mins,
            "total_hours": round(total_mins / 60.0, 2),
            "session_count": len(day_slots),
            "completed_count": sum(1 for s in day_slots if s["is_completed"]),
            "focus_subjects": focus,
            "target_summary": (
                f"Complete {len(day_slots)} sessions ({round(total_mins / 60.0, 1)}h) focusing on {focus}"
                if day_slots
                else "No sessions scheduled."
            ),
        }

    total_slots = len(slots_models)
    completed_slots = sum(1 for s in slots_models if s.is_completed)
    return {
        "days": days,
        "daily_targets": daily_targets,
        "slots": [s.to_dict() for s in slots_models],
        "completion_pct": round((completed_slots / total_slots) * 100.0, 1) if total_slots else 0.0,
        "completed_count": completed_slots,
        "total_count": total_slots,
    }


@planner_bp.get("/schedule")
@login_required
def get_schedule(user: User):
    slots = (
        StudySchedule.query.filter_by(user_id=user.id)
        .order_by(StudySchedule.slot_order.asc(), StudySchedule.id.asc())
        .all()
    )
    return jsonify(_build_schedule_response(user, slots)), 200


@planner_bp.post("/schedule/generate")
@login_required
def generate_schedule(user: User):
    data = request.get_json(silent=True) or {}

    daily_hours = user.daily_target_hours
    if "daily_target_hours" in data:
        daily_hours, err = parse_float(data["daily_target_hours"], "Daily target hours", 1.0, 14.0)
        if err:
            return jsonify({"error": err}), 400
        user.daily_target_hours = daily_hours

    preferred_time = str(data.get("preferred_study_time", user.preferred_study_time)).strip().lower()
    if preferred_time in {"morning", "afternoon", "evening", "flexible"}:
        user.preferred_study_time = preferred_time
    else:
        preferred_time = user.preferred_study_time

    learning_style = str(data.get("learning_style", user.learning_style)).strip().lower()
    if learning_style in {"balanced", "pomodoro", "deep_work"}:
        user.learning_style = learning_style
    else:
        learning_style = user.learning_style

    ctx = load_user_context(user)
    if not ctx["subjects"]:
        return jsonify({"error": "Please add at least one subject before generating a schedule."}), 400

    plan = scheduler.generate_weekly_schedule(
        subjects=ctx["subjects"],
        daily_target_hours=daily_hours,
        preferred_study_time=preferred_time,
        learning_style=learning_style,
        assessments=ctx["assessments"],
        study_logs=ctx["study_logs"],
    )

    StudySchedule.query.filter_by(user_id=user.id).delete()
    db.session.flush()

    created_slots = []
    for slot in plan["slots"]:
        row = StudySchedule(
            user_id=user.id,
            subject_id=slot["subject_id"],
            day_of_week=slot["day_of_week"],
            slot_order=slot["slot_order"],
            start_time=slot["start_time"],
            end_time=slot["end_time"],
            duration_minutes=slot["duration_minutes"],
            break_minutes=slot["break_minutes"],
            topic=slot["topic"],
            session_type=slot["session_type"],
            learning_target=slot["learning_target"],
            is_completed=False,
        )
        db.session.add(row)
        created_slots.append(row)

    db.session.commit()
    resp = _build_schedule_response(user, created_slots)
    resp["message"] = "Personalized weekly study schedule regenerated dynamically."
    return jsonify(resp), 200


@planner_bp.post("/schedule")
@login_required
def create_schedule_slot(user: User):
    data = request.get_json(silent=True) or {}
    subj_id, err = parse_int(data.get("subject_id"), "Subject", 1)
    if err:
        return jsonify({"error": err}), 400
    subj = Subject.query.filter_by(id=subj_id, user_id=user.id).first()
    if not subj:
        return jsonify({"error": "Subject not found."}), 404

    day_of_week = str(data.get("day_of_week", "")).strip()
    if day_of_week not in DAYS_OF_WEEK:
        return jsonify({"error": "Invalid day of week."}), 400

    duration, err = parse_int(data.get("duration_minutes", 60), "Duration (minutes)", 15, 240)
    if err:
        return jsonify({"error": err}), 400
    break_mins, err = parse_int(data.get("break_minutes", 10), "Break (minutes)", 0, 60)
    if err:
        return jsonify({"error": err}), 400

    topic = str(data.get("topic", "")).strip()
    if not topic:
        return jsonify({"error": "Topic is required."}), 400

    session_type = str(data.get("session_type", "study")).strip().lower()
    if session_type not in VALID_SESSION_TYPES:
        return jsonify({"error": "Invalid session type."}), 400

    existing_count = StudySchedule.query.filter_by(user_id=user.id, day_of_week=day_of_week).count()
    slot = StudySchedule(
        user_id=user.id,
        subject_id=subj.id,
        day_of_week=day_of_week,
        slot_order=existing_count + 1,
        start_time=str(data.get("start_time", "6:00 PM")).strip() or "6:00 PM",
        end_time=str(data.get("end_time", "7:00 PM")).strip() or "7:00 PM",
        duration_minutes=duration,
        break_minutes=break_mins,
        topic=topic,
        session_type=session_type,
        learning_target=str(data.get("learning_target", f"Complete {topic}")).strip() or f"Complete {topic}",
        is_completed=False,
    )
    db.session.add(slot)
    db.session.commit()
    return jsonify({"message": "Study session added to timetable.", "slot": slot.to_dict()}), 201


@planner_bp.put("/schedule/<int:slot_id>")
@login_required
def update_schedule_slot(user: User, slot_id: int):
    slot = StudySchedule.query.filter_by(id=slot_id, user_id=user.id).first()
    if not slot:
        return jsonify({"error": "Schedule slot not found."}), 404

    data = request.get_json(silent=True) or {}

    if "subject_id" in data:
        subj_id, err = parse_int(data["subject_id"], "Subject", 1)
        if err:
            return jsonify({"error": err}), 400
        subj = Subject.query.filter_by(id=subj_id, user_id=user.id).first()
        if not subj:
            return jsonify({"error": "Subject not found."}), 404
        slot.subject_id = subj.id

    if "day_of_week" in data and data["day_of_week"] in DAYS_OF_WEEK:
        slot.day_of_week = data["day_of_week"]
    if "start_time" in data:
        slot.start_time = str(data["start_time"]).strip() or slot.start_time
    if "end_time" in data:
        slot.end_time = str(data["end_time"]).strip() or slot.end_time
    if "duration_minutes" in data:
        dur, err = parse_int(data["duration_minutes"], "Duration (minutes)", 15, 240)
        if err:
            return jsonify({"error": err}), 400
        slot.duration_minutes = dur
    if "break_minutes" in data:
        brk, err = parse_int(data["break_minutes"], "Break (minutes)", 0, 60)
        if err:
            return jsonify({"error": err}), 400
        slot.break_minutes = brk
    if "topic" in data:
        topic = str(data["topic"]).strip()
        if not topic:
            return jsonify({"error": "Topic cannot be empty."}), 400
        slot.topic = topic
    if "session_type" in data:
        stype = str(data["session_type"]).strip().lower()
        if stype not in VALID_SESSION_TYPES:
            return jsonify({"error": "Invalid session type."}), 400
        slot.session_type = stype
    if "learning_target" in data:
        slot.learning_target = str(data["learning_target"]).strip() or slot.learning_target
    if "is_completed" in data:
        slot.is_completed = bool(data["is_completed"])

    db.session.commit()
    return jsonify({"message": "Schedule slot updated.", "slot": slot.to_dict()}), 200


@planner_bp.post("/schedule/<int:slot_id>/toggle")
@login_required
def toggle_schedule_slot(user: User, slot_id: int):
    slot = StudySchedule.query.filter_by(id=slot_id, user_id=user.id).first()
    if not slot:
        return jsonify({"error": "Schedule slot not found."}), 404

    slot.is_completed = not bool(slot.is_completed)
    # Optionally log study activity when user marks a slot complete
    data = request.get_json(silent=True) or {}
    if slot.is_completed and data.get("log_activity", True):
        db.session.add(
            StudyLog(
                user_id=user.id,
                subject_id=slot.subject_id,
                topic=slot.topic,
                duration_minutes=slot.duration_minutes,
                session_type=slot.session_type,
                notes=f"Completed planned {slot.day_of_week} session",
                logged_date=date.today(),
            )
        )

    db.session.commit()
    return jsonify({"message": "Session status updated.", "slot": slot.to_dict()}), 200


@planner_bp.delete("/schedule/<int:slot_id>")
@login_required
def delete_schedule_slot(user: User, slot_id: int):
    slot = StudySchedule.query.filter_by(id=slot_id, user_id=user.id).first()
    if not slot:
        return jsonify({"error": "Schedule slot not found."}), 404
    db.session.delete(slot)
    db.session.commit()
    return jsonify({"message": "Schedule slot removed."}), 200
