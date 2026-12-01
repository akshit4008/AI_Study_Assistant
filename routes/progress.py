"""Daily study activity tracking, streaks, topic progress, weekly report, and data export."""

from datetime import date, datetime, timedelta
from flask import Blueprint, jsonify, request, Response
from database import db
from database.models import User, Subject, StudyLog
from ai_engine.analyzer import AcademicAnalyzer
from routes.helpers import login_required, load_user_context, parse_int

progress_bp = Blueprint("progress", __name__)
analyzer = AcademicAnalyzer()


@progress_bp.get("/progress")
@login_required
def get_progress(user: User):
    ctx = load_user_context(user)
    analysis = analyzer.analyze(ctx["subjects"], assessments=ctx["assessments"])
    logs = ctx["study_logs_models"]

    today = date.today()
    # Build last 7 days activity breakdown
    daily_series = []
    for offset in range(6, -1, -1):
        day_date = today - timedelta(days=offset)
        day_mins = sum(l.duration_minutes for l in logs if l.logged_date == day_date)
        daily_series.append({
            "date": day_date.isoformat(),
            "label": day_date.strftime("%a %d"),
            "minutes": day_mins,
            "hours": round(day_mins / 60.0, 2),
        })

    # Subject-wise logged minutes
    subject_minutes = {s["name"]: 0 for s in ctx["subjects"]}
    for log in logs:
        if log.subject:
            subject_minutes[log.subject.name] = subject_minutes.get(log.subject.name, 0) + log.duration_minutes

    weekly_total_minutes = sum(d["minutes"] for d in daily_series)
    weekly_total_hours = round(weekly_total_minutes / 60.0, 2)
    weekly_target_hours = round(user.daily_target_hours * 7.0, 1)
    goal_adherence_pct = round(min(100.0, (weekly_total_hours / max(weekly_target_hours, 1.0)) * 100.0), 1)

    total_slots = len(ctx["schedule_slots"])
    completed_slots = sum(1 for s in ctx["schedule_slots"] if s["is_completed"])

    completed_topics_total = analysis["summary"]["total_completed_topics"]
    all_topics_total = analysis["summary"]["total_topics"]
    pending_topics_total = max(0, all_topics_total - completed_topics_total)

    weekly_report = {
        "period": f"{(today - timedelta(days=6)).isoformat()} to {today.isoformat()}",
        "weekly_hours_logged": weekly_total_hours,
        "weekly_target_hours": weekly_target_hours,
        "goal_adherence_pct": goal_adherence_pct,
        "sessions_logged_7d": sum(1 for l in logs if l.logged_date and l.logged_date >= today - timedelta(days=6)),
        "schedule_completion_pct": round((completed_slots / total_slots) * 100.0, 1) if total_slots else 0.0,
        "average_score_pct": analysis["summary"]["average_percentage"],
        "trend_delta": analysis["summary"]["overall_trend_delta"],
        "streak_days": ctx["streak_days"],
        "top_studied_subject": max(subject_minutes.items(), key=lambda kv: kv[1])[0] if subject_minutes else "N/A",
    }

    return jsonify({
        "streak_days": ctx["streak_days"],
        "daily_series": daily_series,
        "subject_hours": [
            {"subject": k, "hours": round(v / 60.0, 2), "minutes": v}
            for k, v in subject_minutes.items()
        ],
        "topics_summary": {
            "completed": completed_topics_total,
            "pending": pending_topics_total,
            "total": all_topics_total,
            "completion_pct": analysis["summary"]["topic_completion_pct"],
            "by_subject": [
                {
                    "id": s["id"],
                    "name": s["name"],
                    "completed_topics": s["completed_topics"],
                    "pending_topics": s["pending_topics"],
                    "difficult_topics": s["difficult_topics"],
                    "completion_pct": s["completion_pct"],
                    "total_topics": s["total_topics"],
                }
                for s in analysis["subjects"]
            ],
        },
        "weekly_report": weekly_report,
        "logs": ctx["study_logs"],
    }), 200


@progress_bp.post("/progress/logs")
@login_required
def create_study_log(user: User):
    data = request.get_json(silent=True) or {}
    subj_id, err = parse_int(data.get("subject_id"), "Subject", 1)
    if err:
        return jsonify({"error": err}), 400

    subj = Subject.query.filter_by(id=subj_id, user_id=user.id).first()
    if not subj:
        return jsonify({"error": "Subject not found."}), 404

    topic = str(data.get("topic", "")).strip()
    if not topic:
        return jsonify({"error": "Topic studied is required."}), 400

    duration, err = parse_int(data.get("duration_minutes"), "Duration (minutes)", 5, 600)
    if err:
        return jsonify({"error": err}), 400

    session_type = str(data.get("session_type", "study")).strip().lower()
    if session_type not in {"study", "revision", "practice"}:
        session_type = "study"

    notes = str(data.get("notes", "")).strip()

    logged_date = date.today()
    if data.get("logged_date"):
        try:
            logged_date = datetime.strptime(str(data["logged_date"]), "%Y-%m-%d").date()
        except ValueError:
            return jsonify({"error": "Logged date must be YYYY-MM-DD."}), 400

    # Optional: mark topic completed if requested
    if data.get("mark_topic_completed"):
        completed = subj.completed_topics
        if topic not in completed:
            completed.append(topic)
            subj.completed_topics = completed
        all_t = subj.all_topics
        if topic not in all_t:
            all_t.append(topic)
            subj.all_topics = all_t
            subj.total_topics = max(subj.total_topics, len(all_t))

    log = StudyLog(
        user_id=user.id,
        subject_id=subj.id,
        topic=topic,
        duration_minutes=duration,
        session_type=session_type,
        notes=notes,
        logged_date=logged_date,
    )
    db.session.add(log)
    db.session.commit()

    return jsonify({"message": "Study session logged!", "log": log.to_dict()}), 201


@progress_bp.delete("/progress/logs/<int:log_id>")
@login_required
def delete_study_log(user: User, log_id: int):
    log = StudyLog.query.filter_by(id=log_id, user_id=user.id).first()
    if not log:
        return jsonify({"error": "Study log not found."}), 404
    db.session.delete(log)
    db.session.commit()
    return jsonify({"message": "Study log deleted."}), 200


@progress_bp.get("/progress/export")
@login_required
def export_report(user: User):
    fmt = request.args.get("format", "json").lower()
    ctx = load_user_context(user)
    analysis = analyzer.analyze(ctx["subjects"], assessments=ctx["assessments"])

    if fmt == "csv":
        lines = ["Subject,Code,Score,Total Marks,Percentage,Previous %,Trend Delta,Classification,Priority Score"]
        for s in analysis["subjects"]:
            lines.append(
                f"\"{s['name']}\",{s['code']},{s['score']},{s['total_marks']},{s['percentage']},"
                f"{s['previous_percentage']},{s['trend_delta']},{s['classification']},{s['priority_score']}"
            )
        csv_body = "\n".join(lines)
        return Response(
            csv_body,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=study_performance_report.csv"},
        )

    return jsonify({
        "exported_at": datetime.utcnow().isoformat(),
        "student": ctx["user_dict"],
        "analysis": analysis,
        "study_logs": ctx["study_logs"],
    }), 200
