"""Context-aware AI Study Assistant chatbot backed by live student data & ML outputs."""

from __future__ import annotations

import re
from datetime import datetime
from ai_engine.recommender import StudyRecommender


SUBJECT_ALIASES = {
    "math": ["mathematics", "maths", "math", "calculus", "linear algebra", "discrete"],
    "dsa": ["data structures", "algorithms", "daa", "dsa", "algorithm"],
    "dbms": ["database", "dbms", "sql"],
    "os": ["operating system", "operating systems", "os"],
    "cn": ["computer networks", "networking", "networks", "cn"],
    "ml": ["machine learning", "ai", "artificial intelligence", "python", "ml"],
}


class StudyAssistantBot:
    """Answers student academic queries using stored performance, schedule, and progress logs."""

    def __init__(self) -> None:
        self.recommender = StudyRecommender()

    def _match_subject(self, query_lower: str, subjects: list[dict]) -> dict | None:
        # 1. Direct name or code match
        for s in subjects:
            name_l = s["name"].lower()
            code_l = (s.get("code") or "").lower()
            if name_l in query_lower or (code_l and code_l in query_lower):
                return s
            for token in re.findall(r"[a-z0-9]+", name_l):
                if len(token) >= 4 and token in query_lower:
                    return s

        # 2. Alias match (e.g., "math" -> "Engineering Mathematics III")
        for key, keywords in SUBJECT_ALIASES.items():
            if any(re.search(rf"\b{re.escape(kw)}\b", query_lower) for kw in keywords):
                for s in subjects:
                    name_l = s["name"].lower()
                    if any(kw in name_l for kw in keywords) or key in name_l:
                        return s
        return None

    def answer(
        self,
        question: str,
        user: dict,
        subjects: list[dict],
        assessments: list[dict] | None = None,
        schedule_slots: list[dict] | None = None,
        study_logs: list[dict] | None = None,
        streak_days: int = 0,
    ) -> dict:
        q = (question or "").strip()
        q_lower = q.lower()

        bundle = self.recommender.recommend(
            subjects=subjects,
            daily_target_hours=user.get("daily_target_hours", 5.0),
            assessments=assessments,
            study_logs=study_logs,
        )
        analysis = bundle["analysis"]
        summary = analysis["summary"]
        analyzed = analysis["subjects"]
        recommendations = bundle["recommendations"]
        revision_queue = bundle["revision_queue"]

        if not analyzed:
            return {
                "intent": "onboarding",
                "reply": (
                    "You haven't added any subjects yet! Head over to **Performance Analysis** to add your subjects "
                    "and test scores, and I'll analyze your weak areas and craft a personalized study plan."
                ),
            }

        matched_subject = self._match_subject(q_lower, analyzed)
        rec_by_id = {r["subject_id"]: r for r in recommendations}
        today_name = datetime.now().strftime("%A")

        # Intent 1: Specific subject hours / advice ("How many hours should I study mathematics?")
        if matched_subject and any(
            kw in q_lower for kw in ["hour", "time", "long", "much", "study", "focus", "how"]
        ):
            rec = rec_by_id[matched_subject["id"]]
            topics_str = ", ".join(rec["revision_topics"][:3]) or "core syllabus modules"
            reply = (
                f"For **{matched_subject['name']}**, I recommend **{rec['recommended_daily_hours']} hours/day** "
                f"({rec['recommended_weekly_hours']} hrs/week).\n\n"
                f"- **Current Standing:** {matched_subject['percentage']}% (**{matched_subject['classification']}** — "
                f"Priority Score {matched_subject['priority_score']}/100)\n"
                f"- **Trend vs Previous Test:** {matched_subject['trend_delta']:+.1f}%\n"
                f"- **Key Topics to Cover:** {topics_str}\n"
                f"- **Strategy:** {rec['recommended_strategy']} (projected +{round(rec['projected_score_2w'] - matched_subject['percentage'], 1)}% in 2 weeks)."
            )
            return {"intent": "subject_hours", "reply": reply}

        # Intent 2: Which subject should I study today?
        if any(kw in q_lower for kw in ["today", "which subject", "what should i study", "next", "start with"]):
            today_slots = [s for s in (schedule_slots or []) if s.get("day_of_week") == today_name and not s.get("is_completed")]
            top_rec = recommendations[0]
            lines = [
                f"Today (**{today_name}**), your #1 priority subject is **{top_rec['subject_name']}** "
                f"({top_rec['percentage']}% · {top_rec['classification']}, recommended **{top_rec['recommended_daily_hours']}h**)."
            ]
            if today_slots:
                lines.append("\n**Your upcoming sessions scheduled for today:**")
                for slot in today_slots[:3]:
                    lines.append(
                        f"- **{slot['start_time']} – {slot['end_time']}**: {slot['subject_name']} — *{slot['topic']}* ({slot['session_type']})"
                    )
            else:
                weak_list = [r["subject_name"] for r in recommendations if r["classification"] == "Weak"]
                if weak_list:
                    lines.append(f"\nFocus first on your weak subjects: **{', '.join(weak_list)}**.")
            return {"intent": "today_priority", "reply": "\n".join(lines)}

        # Intent 3: Which topics require more revision?
        if any(kw in q_lower for kw in ["topic", "revision", "revise", "difficult", "hard", "weak topic"]):
            if revision_queue:
                lines = ["Based on your difficult-topic tags and subject scores, these topics need **priority revision**:\n"]
                for item in revision_queue[:6]:
                    lines.append(
                        f"- **{item['topic']}** (*{item['subject_name']}*) — **{item['urgency']} Urgency** · Suggested {item['suggested_minutes']} min"
                    )
                lines.append("\nTip: Use active recall and solve 5-8 timed problems per difficult topic before moving on.")
                return {"intent": "revision_topics", "reply": "\n".join(lines)}
            return {
                "intent": "revision_topics",
                "reply": "You haven't flagged any difficult topics yet! Mark tricky chapters in **Performance Analysis** to build a targeted revision queue.",
            }

        # Intent 4: Am I improving compared to my previous test?
        if any(kw in q_lower for kw in ["improv", "previous", "trend", "better", "progress", "compare", "score"]):
            delta = summary["overall_trend_delta"]
            verb = "improving" if delta > 0 else ("slightly behind" if delta < 0 else "holding steady")
            improved = [s for s in analyzed if s["trend_delta"] > 0]
            declined = [s for s in analyzed if s["trend_delta"] < 0]

            lines = [
                f"Overall, you are **{verb}**! Your average moved from **{summary['previous_average_percentage']}%** to **{summary['average_percentage']}%** (**{delta:+.2f}%**)."
            ]
            if improved:
                top_imp = max(improved, key=lambda s: s["trend_delta"])
                lines.append(
                    f"- **Biggest Gain:** {top_imp['name']} (**+{top_imp['trend_delta']}%**, now {top_imp['percentage']}%)"
                )
            if declined:
                top_dec = min(declined, key=lambda s: s["trend_delta"])
                lines.append(
                    f"- **Needs Recovery:** {top_dec['name']} (**{top_dec['trend_delta']}%**, now {top_dec['percentage']}%)"
                )
            if streak_days > 0:
                lines.append(f"- **Current Study Streak:** {streak_days} consecutive day(s).")
            return {"intent": "performance_trend", "reply": "\n".join(lines)}

        # Intent 5: Weak / Strong subjects overview
        if any(kw in q_lower for kw in ["weak", "strong", "classification", "summary", "overview", "performance"]):
            weak_names = ", ".join(f"{s['name']} ({s['percentage']}%)" for s in analysis["groups"]["Weak"]) or "None"
            avg_names = ", ".join(f"{s['name']} ({s['percentage']}%)" for s in analysis["groups"]["Average"]) or "None"
            strong_names = ", ".join(f"{s['name']} ({s['percentage']}%)" for s in analysis["groups"]["Strong"]) or "None"
            reply = (
                f"Here is your ML-classified academic breakdown (Overall Avg: **{summary['average_percentage']}%**, Grade **{summary['overall_grade']}**):\n\n"
                f"- **Weak Subjects:** {weak_names}\n"
                f"- **Average Subjects:** {avg_names}\n"
                f"- **Strong Subjects:** {strong_names}"
            )
            return {"intent": "classification_summary", "reply": reply}

        # Intent 6: Streak / Weekly activity / Schedule
        if any(kw in q_lower for kw in ["streak", "schedule", "timetable", "plan"]):
            completed_slots = sum(1 for s in (schedule_slots or []) if s.get("is_completed"))
            total_slots = len(schedule_slots or [])
            plan_pct = round((completed_slots / total_slots) * 100, 1) if total_slots else 0.0
            total_logged_hrs = round(sum(int(l.get("duration_minutes") or 0) for l in (study_logs or [])) / 60.0, 1)
            reply = (
                f"Here is your study execution snapshot:\n\n"
                f"- **Study Streak:** {streak_days} day(s)\n"
                f"- **Weekly Plan Completion:** {completed_slots}/{total_slots} sessions (**{plan_pct}%**)\n"
                f"- **Total Logged Study Time:** {total_logged_hrs} hours\n"
                f"- **Daily Target:** {user.get('daily_target_hours', 5.0)} hours/day ({user.get('preferred_study_time', 'evening').title()} schedule)"
            )
            return {"intent": "progress_snapshot", "reply": reply}

        # Fallback: Personalized executive summary + prompt suggestions
        top_rec = recommendations[0]
        reply = (
            f"Hi {user.get('name', 'Student').split()[0]}! Your overall average is **{summary['average_percentage']}%** "
            f"({summary['overall_trend_delta']:+.1f}% vs previous test) across **{summary['total_subjects']} subjects**.\n\n"
            f"- **Top Priority Right Now:** {top_rec['subject_name']} ({top_rec['percentage']}%, {top_rec['recommended_daily_hours']}h/day)\n"
            f"- **Topics Needing Revision:** {len(revision_queue)} flagged topic(s)\n\n"
            "Try asking me:\n"
            "- *Which subject should I study today?*\n"
            f"- *How many hours should I study {top_rec['subject_name']}?*\n"
            "- *Which topics require more revision?*\n"
            "- *Am I improving compared to my previous test?*"
        )
        return {"intent": "general", "reply": reply}
