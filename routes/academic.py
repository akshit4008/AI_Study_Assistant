"""Dashboard overview, subject performance CRUD, and assessment history routes."""

from datetime import date, datetime, timedelta
from flask import Blueprint, jsonify, request
from database import db
from database.models import User, Subject, AssessmentHistory
from ai_engine.recommender import StudyRecommender
from routes.helpers import login_required, load_user_context, parse_float, parse_int, parse_topics_input

academic_bp = Blueprint("academic", __name__)
recommender = StudyRecommender()


@academic_bp.get("/dashboard")
@login_required
def get_dashboard(user: User):
    ctx = load_user_context(user)
    rec_bundle = recommender.recommend(
        subjects=ctx["subjects"],
        daily_target_hours=user.daily_target_hours,
        assessments=ctx["assessments"],
        study_logs=ctx["study_logs"],
    )
    analysis = rec_bundle["analysis"]
    summary = analysis["summary"]

    slots = ctx["schedule_slots"]
    total_slots = len(slots)
    completed_slots = sum(1 for s in slots if s["is_completed"])
    plan_completion_pct = round((completed_slots / total_slots) * 100.0, 1) if total_slots else 0.0

    # Compute average daily study hours over the last 7 days from study_logs
    today = date.today()
    week_ago = today - timedelta(days=6)
    recent_minutes = sum(
        log.duration_minutes
        for log in ctx["study_logs_models"]
        if log.logged_date and log.logged_date >= week_ago
    )
    actual_daily_hours = round((recent_minutes / 7.0) / 60.0, 2)

    today_name = datetime.now().strftime("%A")
    today_slots = [s for s in slots if s["day_of_week"] == today_name]
    upcoming_revisions = [
        s for s in slots if s["session_type"] == "revision" and not s["is_completed"]
    ][:5]

    return jsonify({
        "user": ctx["user_dict"],
        "kpis": {
            "total_subjects": summary["total_subjects"],
            "overall_grade": summary["overall_grade"],
            "performance_status": summary["performance_status"],
            "average_percentage": summary["average_percentage"],
            "overall_trend_delta": summary["overall_trend_delta"],
            "target_daily_hours": user.daily_target_hours,
            "actual_daily_hours": actual_daily_hours,
            "plan_completion_pct": plan_completion_pct,
            "completed_sessions": completed_slots,
            "total_sessions": total_slots,
            "upcoming_revision_count": len(upcoming_revisions),
            "streak_days": ctx["streak_days"],
        },
        "classification_counts": {
            "Strong": summary["strong_count"],
            "Average": summary["average_count"],
            "Weak": summary["weak_count"],
        },
        "subjects": analysis["subjects"],
        "recommendations": rec_bundle["recommendations"],
        "revision_queue": rec_bundle["revision_queue"][:5],
        "upcoming_revisions": upcoming_revisions,
        "today_day": today_name,
        "today_slots": today_slots,
        "insights": rec_bundle["insights"],
    }), 200


@academic_bp.get("/performance")
@login_required
def get_performance(user: User):
    ctx = load_user_context(user)
    rec_bundle = recommender.recommend(
        subjects=ctx["subjects"],
        daily_target_hours=user.daily_target_hours,
        assessments=ctx["assessments"],
        study_logs=ctx["study_logs"],
    )
    return jsonify({
        "summary": rec_bundle["analysis"]["summary"],
        "subjects": rec_bundle["analysis"]["subjects"],
        "groups": rec_bundle["analysis"]["groups"],
        "assessments": ctx["assessments"],
        "insights": rec_bundle["insights"],
    }), 200


@academic_bp.post("/subjects")
@login_required
def create_subject(user: User):
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    code = str(data.get("code", "")).strip().upper()

    if len(name) < 2:
        return jsonify({"error": "Subject name must be at least 2 characters."}), 400

    total_marks, err = parse_float(data.get("total_marks", 100), "Total marks", 1.0, 1000.0)
    if err:
        return jsonify({"error": err}), 400

    score, err = parse_float(data.get("score"), "Test score", 0.0, total_marks)
    if err:
        return jsonify({"error": err}), 400

    prev_raw = data.get("previous_score", score)
    previous_score, err = parse_float(prev_raw, "Previous score", 0.0, total_marks)
    if err:
        return jsonify({"error": err}), 400

    target_score, err = parse_float(data.get("target_score", 85), "Target score", 1.0, 100.0)
    if err:
        return jsonify({"error": err}), 400

    completed = parse_topics_input(data.get("completed_topics"))
    difficult = parse_topics_input(data.get("difficult_topics"))
    all_topics = parse_topics_input(data.get("all_topics"))

    merged_topics = list(dict.fromkeys(all_topics + completed + difficult))
    total_topics_raw = data.get("total_topics", max(len(merged_topics), 6))
    total_topics, err = parse_int(total_topics_raw, "Total topics", 1, 100)
    if err:
        return jsonify({"error": err}), 400
    total_topics = max(total_topics, len(merged_topics))

    subj = Subject(
        user_id=user.id,
        name=name,
        code=code,
        score=score,
        total_marks=total_marks,
        previous_score=previous_score,
        target_score=target_score,
        total_topics=total_topics,
    )
    subj.all_topics = merged_topics
    subj.completed_topics = completed
    subj.difficult_topics = difficult
    db.session.add(subj)
    db.session.flush()

    # Create baseline assessment history entries for trend charts
    today = date.today()
    prev_pct = round((previous_score / total_marks) * 100.0, 2)
    curr_pct = round((score / total_marks) * 100.0, 2)
    if previous_score != score:
        db.session.add(
            AssessmentHistory(
                user_id=user.id,
                subject_id=subj.id,
                title="Previous Assessment",
                score=previous_score,
                total_marks=total_marks,
                percentage=prev_pct,
                recorded_at=today - timedelta(days=14),
            )
        )
    db.session.add(
        AssessmentHistory(
            user_id=user.id,
            subject_id=subj.id,
            title="Latest Assessment",
            score=score,
            total_marks=total_marks,
            percentage=curr_pct,
            recorded_at=today,
        )
    )
    db.session.commit()

    return jsonify({"message": f"Subject '{subj.name}' added.", "subject": subj.to_dict()}), 201


@academic_bp.put("/subjects/<int:subject_id>")
@login_required
def update_subject(user: User, subject_id: int):
    subj = Subject.query.filter_by(id=subject_id, user_id=user.id).first()
    if not subj:
        return jsonify({"error": "Subject not found."}), 404

    data = request.get_json(silent=True) or {}

    if "name" in data:
        name = str(data["name"]).strip()
        if len(name) < 2:
            return jsonify({"error": "Subject name must be at least 2 characters."}), 400
        subj.name = name

    if "code" in data:
        subj.code = str(data["code"]).strip().upper()

    total_marks = subj.total_marks
    if "total_marks" in data:
        total_marks, err = parse_float(data["total_marks"], "Total marks", 1.0, 1000.0)
        if err:
            return jsonify({"error": err}), 400
        subj.total_marks = total_marks

    old_score = subj.score
    if "score" in data:
        score, err = parse_float(data["score"], "Test score", 0.0, total_marks)
        if err:
            return jsonify({"error": err}), 400
        subj.score = score

    if "previous_score" in data:
        prev_score, err = parse_float(data["previous_score"], "Previous score", 0.0, total_marks)
        if err:
            return jsonify({"error": err}), 400
        subj.previous_score = prev_score

    if "target_score" in data:
        target, err = parse_float(data["target_score"], "Target score", 1.0, 100.0)
        if err:
            return jsonify({"error": err}), 400
        subj.target_score = target

    if "completed_topics" in data:
        subj.completed_topics = parse_topics_input(data["completed_topics"])
    if "difficult_topics" in data:
        subj.difficult_topics = parse_topics_input(data["difficult_topics"])
    if "all_topics" in data:
        subj.all_topics = parse_topics_input(data["all_topics"])
    else:
        subj.all_topics = list(dict.fromkeys(subj.all_topics + subj.completed_topics + subj.difficult_topics))

    if "total_topics" in data:
        tt, err = parse_int(data["total_topics"], "Total topics", 1, 100)
        if err:
            return jsonify({"error": err}), 400
        subj.total_topics = max(tt, len(subj.all_topics))

    if subj.score != old_score:
        pct = round((subj.score / subj.total_marks) * 100.0, 2)
        db.session.add(
            AssessmentHistory(
                user_id=user.id,
                subject_id=subj.id,
                title="Updated Score",
                score=subj.score,
                total_marks=subj.total_marks,
                percentage=pct,
                recorded_at=date.today(),
            )
        )

    db.session.commit()
    return jsonify({"message": f"Subject '{subj.name}' updated.", "subject": subj.to_dict()}), 200


@academic_bp.delete("/subjects/<int:subject_id>")
@login_required
def delete_subject(user: User, subject_id: int):
    subj = Subject.query.filter_by(id=subject_id, user_id=user.id).first()
    if not subj:
        return jsonify({"error": "Subject not found."}), 404
    db.session.delete(subj)
    db.session.commit()
    return jsonify({"message": f"Subject '{subj.name}' deleted."}), 200


@academic_bp.post("/assessments")
@login_required
def record_assessment(user: User):
    data = request.get_json(silent=True) or {}
    subj_id, err = parse_int(data.get("subject_id"), "Subject ID", 1)
    if err:
        return jsonify({"error": err}), 400

    subj = Subject.query.filter_by(id=subj_id, user_id=user.id).first()
    if not subj:
        return jsonify({"error": "Subject not found."}), 404

    title = str(data.get("title", "Quiz / Test")).strip() or "Quiz / Test"
    total_marks, err = parse_float(data.get("total_marks", subj.total_marks), "Total marks", 1.0, 1000.0)
    if err:
        return jsonify({"error": err}), 400

    score, err = parse_float(data.get("score"), "Score", 0.0, total_marks)
    if err:
        return jsonify({"error": err}), 400

    # Shift current score into previous_score normalized to new total_marks
    subj.previous_score = round((subj.percentage / 100.0) * total_marks, 2)
    subj.score = score
    subj.total_marks = total_marks

    pct = round((score / total_marks) * 100.0, 2)
    assessment = AssessmentHistory(
        user_id=user.id,
        subject_id=subj.id,
        title=title,
        score=score,
        total_marks=total_marks,
        percentage=pct,
        recorded_at=date.today(),
    )
    db.session.add(assessment)
    db.session.commit()

    return jsonify({
        "message": f"Recorded '{title}' ({pct}%) for {subj.name}.",
        "assessment": assessment.to_dict(),
        "subject": subj.to_dict(),
    }), 201
