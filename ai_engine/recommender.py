"""Dynamic AI study recommendation engine driven by ML analysis and study logs."""

from __future__ import annotations

import numpy as np
from ai_engine.analyzer import AcademicAnalyzer


class StudyRecommender:
    """Computes personalized study hours, revision topics, and improvement projections."""

    def __init__(self) -> None:
        self.analyzer = AcademicAnalyzer()

    def recommend(
        self,
        subjects: list[dict],
        daily_target_hours: float = 5.0,
        assessments: list[dict] | None = None,
        study_logs: list[dict] | None = None,
    ) -> dict:
        analysis = self.analyzer.analyze(subjects, assessments=assessments)
        analyzed_subjects = analysis["subjects"]

        if not analyzed_subjects:
            return {
                "analysis": analysis,
                "daily_target_hours": daily_target_hours,
                "recommendations": [],
                "revision_queue": [],
                "insights": [
                    "Add your subjects and latest test scores in Performance Analysis to unlock personalized AI recommendations."
                ],
            }

        daily_target_hours = max(1.0, min(float(daily_target_hours or 5.0), 14.0))

        # Aggregate recent study minutes per subject to detect under-studied subjects
        logged_minutes_by_subject: dict[int, int] = {}
        for log in study_logs or []:
            sid = log.get("subject_id")
            if sid is not None:
                logged_minutes_by_subject[sid] = logged_minutes_by_subject.get(sid, 0) + int(
                    log.get("duration_minutes") or 0
                )

        priorities = np.array([s["priority_score"] for s in analyzed_subjects], dtype=float)
        # Boost weight slightly for Weak subjects and under-logged subjects
        weights = priorities.copy()
        for idx, subj in enumerate(analyzed_subjects):
            if subj["classification"] == "Weak":
                weights[idx] *= 1.25
            elif subj["classification"] == "Strong":
                weights[idx] *= 0.75

            if logged_minutes_by_subject:
                avg_logged = np.mean(list(logged_minutes_by_subject.values()))
                subj_logged = logged_minutes_by_subject.get(subj["id"], 0)
                if subj_logged < 0.6 * avg_logged and subj["classification"] != "Strong":
                    weights[idx] *= 1.12

        total_weight = float(np.sum(weights)) or 1.0
        raw_hours = (weights / total_weight) * daily_target_hours

        # Enforce practical minimum (0.35h) and round to nearest 0.25h
        allocated_hours = [max(0.35, float(h)) for h in raw_hours]
        scale = daily_target_hours / sum(allocated_hours)
        allocated_hours = [round((h * scale) * 4) / 4 for h in allocated_hours]
        # Correct any rounding drift on the highest priority subject
        drift = round(daily_target_hours - sum(allocated_hours), 2)
        if allocated_hours:
            allocated_hours[0] = max(0.25, round(allocated_hours[0] + drift, 2))

        recommendations = []
        revision_queue = []

        for rank, (subj, rec_hours) in enumerate(zip(analyzed_subjects, allocated_hours), start=1):
            difficult = subj["difficult_topics"]
            pending = subj["pending_topics"]

            revision_topics = list(dict.fromkeys(difficult + pending[:2]))
            if not revision_topics and subj["completed_topics"]:
                revision_topics = subj["completed_topics"][:2]

            if subj["classification"] == "Weak":
                attention_level = "Critical Priority"
                recommended_strategy = "Daily concept rebuild + solved examples + 25m active recall"
            elif subj["classification"] == "Average":
                attention_level = "High Focus"
                recommended_strategy = "Targeted practice on weak subtopics + timed revision"
            else:
                attention_level = "Maintenance"
                recommended_strategy = "Spaced-repetition review + mock problem drills"

            # Projected score uplift over 2 weeks of following recommended hours
            gap = max(0.0, 96.0 - subj["percentage"])
            projected_gain = min(gap, round(rec_hours * 3.8 + (2.5 if subj["classification"] == "Weak" else 1.2), 1))
            projected_score = round(min(98.0, subj["percentage"] + projected_gain), 1)

            reason_parts = [f"Score is {subj['percentage']}% ({subj['classification']})"]
            if subj["trend_delta"] < 0:
                reason_parts.append(f"down {abs(subj['trend_delta'])}% from previous test")
            elif subj["trend_delta"] > 0:
                reason_parts.append(f"improving (+{subj['trend_delta']}%)")
            if difficult:
                reason_parts.append(f"{len(difficult)} difficult topic(s) flagged")

            rec_entry = {
                "rank": rank,
                "subject_id": subj["id"],
                "subject_name": subj["name"],
                "subject_code": subj["code"],
                "classification": subj["classification"],
                "percentage": subj["percentage"],
                "trend_delta": subj["trend_delta"],
                "priority_score": subj["priority_score"],
                "attention_level": attention_level,
                "recommended_daily_hours": rec_hours,
                "recommended_daily_minutes": int(round(rec_hours * 60)),
                "recommended_weekly_hours": round(rec_hours * 7, 1),
                "revision_topics": revision_topics,
                "difficult_topics": difficult,
                "pending_topics": pending,
                "recommended_strategy": recommended_strategy,
                "projected_score_2w": projected_score,
                "reasoning": "; ".join(reason_parts) + ".",
            }
            recommendations.append(rec_entry)

            for topic in difficult:
                revision_queue.append({
                    "subject_id": subj["id"],
                    "subject_name": subj["name"],
                    "topic": topic,
                    "urgency": "High" if subj["classification"] == "Weak" else "Medium",
                    "classification": subj["classification"],
                    "suggested_minutes": 45 if subj["classification"] == "Weak" else 30,
                    "reason": f"Marked difficult in {subj['name']} ({subj['percentage']}%)",
                })

        # Sort revision queue by urgency
        revision_queue.sort(key=lambda r: (0 if r["urgency"] == "High" else 1, r["subject_name"]))

        insights = self._build_insights(analysis["summary"], recommendations, revision_queue)

        return {
            "analysis": analysis,
            "daily_target_hours": daily_target_hours,
            "recommendations": recommendations,
            "revision_queue": revision_queue,
            "insights": insights,
        }

    @staticmethod
    def _build_insights(summary: dict, recommendations: list[dict], revision_queue: list[dict]) -> list[str]:
        insights = []
        weak_recs = [r for r in recommendations if r["classification"] == "Weak"]
        if weak_recs:
            names = ", ".join(r["subject_name"] for r in weak_recs)
            total_weak_hrs = round(sum(r["recommended_daily_hours"] for r in weak_recs), 2)
            insights.append(
                f"Priority Focus: Allocate {total_weak_hrs}h/day to weak subjects ({names}) to close score gaps fastest."
            )

        declining = [r for r in recommendations if r["trend_delta"] < -2]
        if declining:
            top_drop = min(declining, key=lambda r: r["trend_delta"])
            insights.append(
                f"Trend Alert: {top_drop['subject_name']} dropped by {abs(top_drop['trend_delta'])}% vs your previous assessment—schedule an immediate concept revision."
            )

        if summary["overall_trend_delta"] > 0:
            insights.append(
                f"Positive Momentum: Your overall average improved by +{summary['overall_trend_delta']}% across subjects."
            )

        if revision_queue:
            top_topics = ", ".join(f"{r['topic']} ({r['subject_name']})" for r in revision_queue[:3])
            insights.append(f"Top Revision Targets: {top_topics}.")

        if not insights:
            insights.append("Your performance is balanced—keep consistent daily study blocks and spaced revision.")

        return insights
