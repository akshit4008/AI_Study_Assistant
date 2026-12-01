"""Academic performance analyzer powered by Pandas, NumPy, and Scikit-learn."""

from __future__ import annotations

from functools import lru_cache
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler


CLASS_LABELS = {0: "Weak", 1: "Average", 2: "Strong"}


@lru_cache(maxsize=1)
def _get_trained_classifier() -> tuple[RandomForestClassifier, StandardScaler]:
    """Train a deterministic academic performance classifier on curated feature vectors.

    Features: [percentage, trend_delta, completion_ratio, difficulty_ratio]
    Labels:   0 -> Weak, 1 -> Average, 2 -> Strong
    """
    rng = np.random.default_rng(42)

    weak_samples = np.column_stack([
        rng.uniform(25, 58, 120),
        rng.uniform(-18, 4, 120),
        rng.uniform(0.10, 0.55, 120),
        rng.uniform(0.25, 0.75, 120),
    ])
    avg_samples = np.column_stack([
        rng.uniform(59, 77, 120),
        rng.uniform(-6, 8, 120),
        rng.uniform(0.45, 0.80, 120),
        rng.uniform(0.10, 0.40, 120),
    ])
    strong_samples = np.column_stack([
        rng.uniform(78, 99, 120),
        rng.uniform(-2, 16, 120),
        rng.uniform(0.70, 1.00, 120),
        rng.uniform(0.00, 0.22, 120),
    ])

    X = np.vstack([weak_samples, avg_samples, strong_samples])
    y = np.concatenate([
        np.zeros(120, dtype=int),
        np.ones(120, dtype=int),
        np.full(120, 2, dtype=int),
    ])

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    clf = RandomForestClassifier(
        n_estimators=80,
        max_depth=6,
        random_state=42,
    )
    clf.fit(X_scaled, y)
    return clf, scaler


def _compute_grade(avg_pct: float) -> str:
    if avg_pct >= 90:
        return "A+"
    if avg_pct >= 80:
        return "A"
    if avg_pct >= 70:
        return "B+"
    if avg_pct >= 60:
        return "B"
    if avg_pct >= 50:
        return "C"
    return "Needs Focus"


class AcademicAnalyzer:
    """Analyzes student subject scores, trends, and topic mastery using ML."""

    def analyze(self, subjects: list[dict], assessments: list[dict] | None = None) -> dict:
        if not subjects:
            return {
                "summary": {
                    "total_subjects": 0,
                    "average_percentage": 0.0,
                    "previous_average_percentage": 0.0,
                    "overall_trend_delta": 0.0,
                    "overall_grade": "N/A",
                    "performance_status": "No Data",
                    "strong_count": 0,
                    "average_count": 0,
                    "weak_count": 0,
                    "total_completed_topics": 0,
                    "total_topics": 0,
                    "topic_completion_pct": 0.0,
                },
                "subjects": [],
                "groups": {"Strong": [], "Average": [], "Weak": []},
            }

        clf, scaler = _get_trained_classifier()
        assessments_df = pd.DataFrame(assessments or [])

        records = []
        for subj in subjects:
            total_marks = max(float(subj.get("total_marks") or 100.0), 1.0)
            score = float(subj.get("score") or 0.0)
            prev_score = float(subj.get("previous_score") or score)
            pct = float(np.clip((score / total_marks) * 100.0, 0.0, 100.0))
            prev_pct = float(np.clip((prev_score / total_marks) * 100.0, 0.0, 100.0))
            trend_delta = round(pct - prev_pct, 2)

            completed = subj.get("completed_topics") or []
            difficult = subj.get("difficult_topics") or []
            all_topics = subj.get("all_topics") or []
            total_topics = max(int(subj.get("total_topics") or 0), len(all_topics), len(completed), 1)

            completion_ratio = float(np.clip(len(completed) / total_topics, 0.0, 1.0))
            difficulty_ratio = float(np.clip(len(difficult) / total_topics, 0.0, 1.0))
            pending_ratio = float(np.clip(1.0 - completion_ratio, 0.0, 1.0))

            # Estimate historical slope via Scikit-learn LinearRegression when history exists
            historical_slope = trend_delta
            projected_next = float(np.clip(pct + 0.35 * trend_delta, 0.0, 100.0))
            if not assessments_df.empty and "subject_id" in assessments_df.columns:
                sub_hist = assessments_df[assessments_df["subject_id"] == subj["id"]].copy()
                if len(sub_hist) >= 2:
                    sub_hist = sub_hist.sort_values("recorded_at")
                    x_idx = np.arange(len(sub_hist)).reshape(-1, 1)
                    y_vals = sub_hist["percentage"].astype(float).values
                    reg = LinearRegression()
                    reg.fit(x_idx, y_vals)
                    historical_slope = round(float(reg.coef_[0]), 2)
                    pred = float(reg.predict(np.array([[len(sub_hist)]]))[0])
                    projected_next = float(np.clip(pred, 0.0, 100.0))

            features = np.array([[pct, trend_delta, completion_ratio, difficulty_ratio]])
            scaled = scaler.transform(features)
            probs = clf.predict_proba(scaled)[0]
            pred_idx = int(np.argmax(probs))
            ml_confidence = round(float(probs[pred_idx]), 3)

            # Enforce transparent academic boundaries so edge cases remain intuitive
            if pct < 60.0:
                classification = "Weak"
            elif pct >= 78.0 and difficulty_ratio <= 0.35:
                classification = "Strong"
            elif pct >= 78.0:
                classification = CLASS_LABELS[pred_idx]
            else:
                classification = CLASS_LABELS[pred_idx] if pct >= 60.0 else "Weak"
                if pct >= 60.0 and pct < 78.0 and classification == "Strong" and trend_delta < 5:
                    classification = "Average"

            deficit = max(0.0, 100.0 - pct)
            decline_penalty = max(0.0, -trend_delta) * 1.5
            priority_score = (
                0.46 * deficit
                + 0.18 * decline_penalty
                + 0.21 * (difficulty_ratio * 100.0)
                + 0.15 * (pending_ratio * 100.0)
            )
            priority_score = round(float(np.clip(priority_score, 8.0, 100.0)), 1)

            if trend_delta > 2.0:
                trend_direction = "improving"
            elif trend_delta < -2.0:
                trend_direction = "declining"
            else:
                trend_direction = "stable"

            pending_topics = subj.get("pending_topics") or [t for t in all_topics if t not in completed]

            records.append({
                "id": subj["id"],
                "name": subj["name"],
                "code": subj.get("code", ""),
                "score": round(score, 2),
                "total_marks": round(total_marks, 2),
                "percentage": round(pct, 2),
                "previous_score": round(prev_score, 2),
                "previous_percentage": round(prev_pct, 2),
                "target_score": round(float(subj.get("target_score") or 85.0), 2),
                "trend_delta": trend_delta,
                "trend_direction": trend_direction,
                "historical_slope": historical_slope,
                "projected_next_score": round(projected_next, 1),
                "classification": classification,
                "ml_confidence": ml_confidence,
                "priority_score": priority_score,
                "total_topics": total_topics,
                "completed_count": len(completed),
                "difficult_count": len(difficult),
                "completion_pct": round(completion_ratio * 100.0, 1),
                "completed_topics": completed,
                "difficult_topics": difficult,
                "pending_topics": pending_topics,
                "all_topics": all_topics,
            })

        df = pd.DataFrame(records).sort_values(by="priority_score", ascending=False)
        sorted_records = df.to_dict(orient="records")

        avg_pct = round(float(df["percentage"].mean()), 2)
        prev_avg_pct = round(float(df["previous_percentage"].mean()), 2)
        overall_delta = round(avg_pct - prev_avg_pct, 2)

        total_completed = int(df["completed_count"].sum())
        total_topics_all = int(df["total_topics"].sum())
        topic_completion_pct = round((total_completed / max(total_topics_all, 1)) * 100.0, 1)

        groups = {
            "Strong": [r for r in sorted_records if r["classification"] == "Strong"],
            "Average": [r for r in sorted_records if r["classification"] == "Average"],
            "Weak": [r for r in sorted_records if r["classification"] == "Weak"],
        }

        if avg_pct >= 78:
            perf_status = "Excellent"
        elif avg_pct >= 65:
            perf_status = "On Track"
        else:
            perf_status = "Needs Attention"

        return {
            "summary": {
                "total_subjects": len(sorted_records),
                "average_percentage": avg_pct,
                "previous_average_percentage": prev_avg_pct,
                "overall_trend_delta": overall_delta,
                "overall_grade": _compute_grade(avg_pct),
                "performance_status": perf_status,
                "strong_count": len(groups["Strong"]),
                "average_count": len(groups["Average"]),
                "weak_count": len(groups["Weak"]),
                "total_completed_topics": total_completed,
                "total_topics": total_topics_all,
                "topic_completion_pct": topic_completion_pct,
            },
            "subjects": sorted_records,
            "groups": groups,
        }
