"""Dynamic 7-day personalized weekly study timetable generator."""

from __future__ import annotations

from datetime import datetime, timedelta
from ai_engine.recommender import StudyRecommender


DAYS_OF_WEEK = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

START_HOUR_BY_PREFERENCE = {
    "morning": (7, 0),
    "afternoon": (14, 0),
    "evening": (18, 0),
    "flexible": (9, 30),
}

BLOCK_STYLE_CONFIG = {
    "pomodoro": {"block_minutes": 45, "break_minutes": 10},
    "balanced": {"block_minutes": 60, "break_minutes": 15},
    "deep_work": {"block_minutes": 75, "break_minutes": 15},
}


def _format_time(dt: datetime) -> str:
    return dt.strftime("%I:%M %p").lstrip("0")


class StudyScheduler:
    """Generates and adapts weekly study timetables from AI recommendations."""

    def __init__(self) -> None:
        self.recommender = StudyRecommender()

    def generate_weekly_schedule(
        self,
        subjects: list[dict],
        daily_target_hours: float = 5.0,
        preferred_study_time: str = "evening",
        learning_style: str = "balanced",
        assessments: list[dict] | None = None,
        study_logs: list[dict] | None = None,
    ) -> dict:
        rec_bundle = self.recommender.recommend(
            subjects=subjects,
            daily_target_hours=daily_target_hours,
            assessments=assessments,
            study_logs=study_logs,
        )
        recommendations = rec_bundle["recommendations"]
        if not recommendations:
            return {"slots": [], "daily_targets": {}, "recommendations": []}

        style_cfg = BLOCK_STYLE_CONFIG.get(learning_style, BLOCK_STYLE_CONFIG["balanced"])
        base_block = style_cfg["block_minutes"]
        break_mins = style_cfg["break_minutes"]

        start_h, start_m = START_HOUR_BY_PREFERENCE.get(preferred_study_time, (18, 0))
        target_daily_minutes = int(round(max(1.0, float(daily_target_hours or 5.0)) * 60))

        # Build rotating topic queues per subject
        topic_queues: dict[int, list[tuple[str, str]]] = {}
        for rec in recommendations:
            q: list[tuple[str, str]] = []
            for t in rec["difficult_topics"]:
                q.append((t, "revision"))
            for t in rec["pending_topics"]:
                q.append((t, "study"))
            if not q:
                q.append((f"{rec['subject_name']} Core Problem Practice", "practice"))
            topic_queues[rec["subject_id"]] = q

        topic_pointers = {rec["subject_id"]: 0 for rec in recommendations}

        slots = []
        daily_targets = {}

        # Weighted slot frequency: Weak subjects appear daily; Average 4-5x/week; Strong 2-3x/week
        for day_idx, day_name in enumerate(DAYS_OF_WEEK):
            # Sunday has ~75% load focused on weekly revision & consolidation
            day_budget = int(target_daily_minutes * 0.75) if day_name == "Sunday" else target_daily_minutes
            day_budget = max(60, day_budget)

            current_dt = datetime(2026, 1, 5, start_h, start_m)
            used_minutes = 0
            slot_order = 1

            # Pick ordered subjects for this day (always starting with top weak/priority subjects)
            day_subjects = []
            for rec in recommendations:
                cls = rec["classification"]
                if cls == "Weak":
                    day_subjects.append(rec)
                elif cls == "Average" and (day_idx + rec["rank"]) % 6 != 0:
                    day_subjects.append(rec)
                elif cls == "Strong" and (day_idx + rec["rank"]) % 2 == 0:
                    day_subjects.append(rec)

            if not day_subjects:
                day_subjects = recommendations[:2]

            # Ensure at least one revision slot on Wednesday, Saturday, Sunday or whenever difficult topics exist
            idx = 0
            while used_minutes + 30 <= day_budget and idx < 8:
                rec = day_subjects[idx % len(day_subjects)]
                sid = rec["subject_id"]
                q = topic_queues[sid]
                ptr = topic_pointers[sid]
                topic, default_type = q[ptr % len(q)]
                topic_pointers[sid] = ptr + 1

                # Compute duration proportional to subject's daily share, bounded cleanly
                ideal_mins = max(35, min(90, rec["recommended_daily_minutes"]))
                if rec["classification"] == "Weak":
                    duration = max(base_block, min(90, int(round(ideal_mins / 5) * 5)))
                else:
                    duration = max(35, min(base_block, int(round(ideal_mins / 5) * 5)))

                remaining = day_budget - used_minutes
                if duration > remaining:
                    duration = max(30, int((remaining // 5) * 5))

                session_type = "revision" if (day_name == "Sunday" or default_type == "revision") else default_type
                if idx % 3 == 2 and session_type == "study":
                    session_type = "practice"

                end_dt = current_dt + timedelta(minutes=duration)

                if session_type == "revision":
                    learning_target = f"Revise {topic} & complete 10 active-recall questions"
                elif session_type == "practice":
                    learning_target = f"Solve 8-10 graded problems on {topic}"
                else:
                    learning_target = f"Master core concepts of {topic} and summarize notes"

                slots.append({
                    "subject_id": sid,
                    "subject_name": rec["subject_name"],
                    "subject_code": rec["subject_code"],
                    "day_of_week": day_name,
                    "slot_order": slot_order,
                    "start_time": _format_time(current_dt),
                    "end_time": _format_time(end_dt),
                    "duration_minutes": duration,
                    "break_minutes": break_mins,
                    "topic": topic,
                    "session_type": session_type,
                    "learning_target": learning_target,
                    "is_completed": False,
                })

                used_minutes += duration
                current_dt = end_dt + timedelta(minutes=break_mins)
                slot_order += 1
                idx += 1

            focus_names = ", ".join(dict.fromkeys(s["subject_name"] for s in slots if s["day_of_week"] == day_name))
            daily_targets[day_name] = {
                "total_minutes": used_minutes,
                "total_hours": round(used_minutes / 60.0, 2),
                "focus_subjects": focus_names,
                "target_summary": f"Complete {slot_order - 1} focused sessions ({round(used_minutes / 60.0, 1)}h) prioritizing {focus_names}",
            }

        return {
            "slots": slots,
            "daily_targets": daily_targets,
            "recommendations": recommendations,
        }
