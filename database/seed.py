"""Sample B.Tech Computer Science dataset seeding utilities."""

from datetime import date, timedelta
from database import db
from database.models import (
    User,
    Subject,
    AssessmentHistory,
    StudySchedule,
    StudyLog,
    ChatMessage,
)
from ai_engine.scheduler import StudyScheduler


SAMPLE_SUBJECTS = [
    {
        "name": "Engineering Mathematics III",
        "code": "MA301",
        "score": 48.0,
        "total_marks": 100.0,
        "previous_score": 56.0,
        "target_score": 78.0,
        "total_topics": 10,
        "all_topics": [
            "Laplace Transforms",
            "Inverse Laplace",
            "Fourier Series",
            "Partial Differential Equations",
            "Complex Integration",
            "Cauchy Residue Theorem",
            "Probability Distributions",
            "Hypothesis Testing",
            "Vector Calculus",
            "Eigenvalues & Diagonalization",
        ],
        "completed_topics": [
            "Laplace Transforms",
            "Fourier Series",
            "Vector Calculus",
            "Eigenvalues & Diagonalization",
        ],
        "difficult_topics": [
            "Partial Differential Equations",
            "Cauchy Residue Theorem",
            "Hypothesis Testing",
        ],
        "history": [
            ("Unit Test 1", 58.0, 28),
            ("Mid-Term Quiz", 56.0, 14),
            ("Internal Assessment 2", 48.0, 3),
        ],
    },
    {
        "name": "Design & Analysis of Algorithms",
        "code": "CS302",
        "score": 54.0,
        "total_marks": 100.0,
        "previous_score": 49.0,
        "target_score": 82.0,
        "total_topics": 10,
        "all_topics": [
            "Asymptotic Complexity",
            "Recurrence Relations",
            "Divide & Conquer",
            "Greedy Algorithms",
            "Dynamic Programming",
            "Graph Traversals (BFS/DFS)",
            "Shortest Paths (Dijkstra/Bellman-Ford)",
            "Minimum Spanning Trees",
            "Backtracking & Branch-Bound",
            "NP-Completeness",
        ],
        "completed_topics": [
            "Asymptotic Complexity",
            "Recurrence Relations",
            "Divide & Conquer",
            "Greedy Algorithms",
            "Graph Traversals (BFS/DFS)",
        ],
        "difficult_topics": [
            "Dynamic Programming",
            "NP-Completeness",
            "Shortest Paths (Dijkstra/Bellman-Ford)",
        ],
        "history": [
            ("Unit Test 1", 46.0, 27),
            ("Mid-Term Quiz", 49.0, 13),
            ("Internal Assessment 2", 54.0, 2),
        ],
    },
    {
        "name": "Operating Systems",
        "code": "CS303",
        "score": 72.0,
        "total_marks": 100.0,
        "previous_score": 70.0,
        "target_score": 85.0,
        "total_topics": 8,
        "all_topics": [
            "Process Lifecycle & Threads",
            "CPU Scheduling Algorithms",
            "Process Synchronization & Semaphores",
            "Deadlock Avoidance & Banker's Algo",
            "Paging & Segmentation",
            "Virtual Memory & Page Replacement",
            "File Systems & Disk Scheduling",
            "I/O Management",
        ],
        "completed_topics": [
            "Process Lifecycle & Threads",
            "CPU Scheduling Algorithms",
            "Process Synchronization & Semaphores",
            "Deadlock Avoidance & Banker's Algo",
            "Paging & Segmentation",
        ],
        "difficult_topics": [
            "Process Synchronization & Semaphores",
            "Virtual Memory & Page Replacement",
        ],
        "history": [
            ("Unit Test 1", 67.0, 26),
            ("Mid-Term Quiz", 70.0, 12),
            ("Internal Assessment 2", 72.0, 2),
        ],
    },
    {
        "name": "Computer Networks",
        "code": "CS304",
        "score": 69.0,
        "total_marks": 100.0,
        "previous_score": 74.0,
        "target_score": 82.0,
        "total_topics": 8,
        "all_topics": [
            "OSI & TCP/IP Reference Models",
            "Data Link Framing & Error Detection",
            "MAC Protocols & Ethernet",
            "IPv4 Subnetting & CIDR",
            "Routing Algorithms (OSPF/BGP)",
            "TCP Congestion Control",
            "UDP & Socket Programming",
            "DNS, HTTP & TLS",
        ],
        "completed_topics": [
            "OSI & TCP/IP Reference Models",
            "Data Link Framing & Error Detection",
            "MAC Protocols & Ethernet",
            "IPv4 Subnetting & CIDR",
            "UDP & Socket Programming",
        ],
        "difficult_topics": [
            "TCP Congestion Control",
            "Routing Algorithms (OSPF/BGP)",
        ],
        "history": [
            ("Unit Test 1", 75.0, 25),
            ("Mid-Term Quiz", 74.0, 11),
            ("Internal Assessment 2", 69.0, 1),
        ],
    },
    {
        "name": "Database Management Systems",
        "code": "CS305",
        "score": 84.0,
        "total_marks": 100.0,
        "previous_score": 76.0,
        "target_score": 90.0,
        "total_topics": 8,
        "all_topics": [
            "ER Modeling & Relational Schema",
            "Relational Algebra",
            "Advanced SQL & Window Functions",
            "Functional Dependencies & Normalization",
            "B+ Trees & Indexing",
            "Query Optimization",
            "ACID & Concurrency Control",
            "Recovery & Two-Phase Locking",
        ],
        "completed_topics": [
            "ER Modeling & Relational Schema",
            "Relational Algebra",
            "Advanced SQL & Window Functions",
            "Functional Dependencies & Normalization",
            "B+ Trees & Indexing",
            "ACID & Concurrency Control",
            "Recovery & Two-Phase Locking",
        ],
        "difficult_topics": ["Query Optimization"],
        "history": [
            ("Unit Test 1", 71.0, 24),
            ("Mid-Term Quiz", 76.0, 10),
            ("Internal Assessment 2", 84.0, 1),
        ],
    },
    {
        "name": "Python & Machine Learning",
        "code": "CS306",
        "score": 89.0,
        "total_marks": 100.0,
        "previous_score": 82.0,
        "target_score": 94.0,
        "total_topics": 8,
        "all_topics": [
            "NumPy & Vectorized Computation",
            "Pandas Data Wrangling",
            "Linear & Logistic Regression",
            "Decision Trees & Random Forests",
            "Model Evaluation & Cross-Validation",
            "Clustering (K-Means)",
            "SVM & Kernel Methods",
            "Feature Engineering Pipelines",
        ],
        "completed_topics": [
            "NumPy & Vectorized Computation",
            "Pandas Data Wrangling",
            "Linear & Logistic Regression",
            "Decision Trees & Random Forests",
            "Model Evaluation & Cross-Validation",
            "Clustering (K-Means)",
            "Feature Engineering Pipelines",
        ],
        "difficult_topics": ["SVM & Kernel Methods"],
        "history": [
            ("Unit Test 1", 79.0, 24),
            ("Mid-Term Quiz", 82.0, 9),
            ("Internal Assessment 2", 89.0, 1),
        ],
    },
]


def seed_sample_data_for_user(user: User, clear_existing: bool = False) -> None:
    """Populate realistic B.Tech CS subjects, assessments, schedule, and logs for a user."""
    if clear_existing:
        ChatMessage.query.filter_by(user_id=user.id).delete()
        StudyLog.query.filter_by(user_id=user.id).delete()
        StudySchedule.query.filter_by(user_id=user.id).delete()
        AssessmentHistory.query.filter_by(user_id=user.id).delete()
        Subject.query.filter_by(user_id=user.id).delete()
        db.session.flush()

    today = date.today()
    created_subjects = []

    for item in SAMPLE_SUBJECTS:
        subj = Subject(
            user_id=user.id,
            name=item["name"],
            code=item["code"],
            score=item["score"],
            total_marks=item["total_marks"],
            previous_score=item["previous_score"],
            target_score=item["target_score"],
            total_topics=item["total_topics"],
        )
        subj.all_topics = item["all_topics"]
        subj.completed_topics = item["completed_topics"]
        subj.difficult_topics = item["difficult_topics"]
        db.session.add(subj)
        db.session.flush()
        created_subjects.append((subj, item["history"]))

    for subj, hist in created_subjects:
        for title, sc, days_ago in hist:
            pct = round((sc / subj.total_marks) * 100.0, 2)
            db.session.add(
                AssessmentHistory(
                    user_id=user.id,
                    subject_id=subj.id,
                    title=title,
                    score=sc,
                    total_marks=subj.total_marks,
                    percentage=pct,
                    recorded_at=today - timedelta(days=days_ago),
                )
            )

    # Seed 6 days of study logs to demonstrate active streak & weekly charts
    log_templates = [
        (0, 90, "revision", "Partial Differential Equations", "Solved 12 boundary-value problems"),
        (0, 75, "study", "Dynamic Programming", "Practiced knapsack & LCS memoization"),
        (1, 60, "revision", "Cauchy Residue Theorem", "Reviewed contour integration poles"),
        (1, 75, "practice", "TCP Congestion Control", "Worked through AIMD & slow-start graphs"),
        (2, 90, "study", "NP-Completeness", "Studied polynomial reductions"),
        (2, 60, "study", "Virtual Memory & Page Replacement", "LRU vs Optimal page fault tracing"),
        (3, 80, "revision", "Dynamic Programming", "Tabulation practice set"),
        (3, 50, "practice", "Query Optimization", "Analyzed join execution plans"),
        (4, 70, "study", "Hypothesis Testing", "Chi-square & t-test formulas"),
        (4, 60, "practice", "SVM & Kernel Methods", "RBF kernel hyperparameter notes"),
        (5, 65, "revision", "Routing Algorithms (OSPF/BGP)", "Dijkstra link-state tables"),
    ]

    subj_list = [s for s, _ in created_subjects]
    for idx, (days_ago, mins, stype, topic, notes) in enumerate(log_templates):
        target_subj = next((s for s in subj_list if topic in s.all_topics), subj_list[idx % len(subj_list)])
        db.session.add(
            StudyLog(
                user_id=user.id,
                subject_id=target_subj.id,
                topic=topic,
                duration_minutes=mins,
                session_type=stype,
                notes=notes,
                logged_date=today - timedelta(days=days_ago),
            )
        )

    db.session.flush()

    # Generate initial personalized weekly schedule dynamically via AI StudyScheduler
    scheduler = StudyScheduler()
    subj_dicts = [s.to_dict() for s in subj_list]
    assess_dicts = [
        a.to_dict() for a in AssessmentHistory.query.filter_by(user_id=user.id).all()
    ]
    log_dicts = [l.to_dict() for l in StudyLog.query.filter_by(user_id=user.id).all()]

    plan = scheduler.generate_weekly_schedule(
        subjects=subj_dicts,
        daily_target_hours=user.daily_target_hours,
        preferred_study_time=user.preferred_study_time,
        learning_style=user.learning_style,
        assessments=assess_dicts,
        study_logs=log_dicts,
    )

    for idx, slot in enumerate(plan["slots"]):
        # Mark first few slots completed so completion % is realistic on first load
        is_done = idx < 6
        db.session.add(
            StudySchedule(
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
                is_completed=is_done,
            )
        )

    db.session.add(
        ChatMessage(
            user_id=user.id,
            sender="assistant",
            intent="welcome",
            message=(
                f"Hello {user.name.split()[0]}! I've analyzed your latest scores across **6 B.Tech CS subjects**. "
                "**Engineering Mathematics III (48%)** and **Design & Analysis of Algorithms (54%)** need immediate priority. "
                "Ask me anything about your daily hours, revision topics, or score trends!"
            ),
        )
    )
    db.session.commit()


def ensure_demo_user() -> User:
    """Create the default demo student account if no demo user exists yet."""
    demo_email = "aarav.sharma@btech.edu"
    user = User.query.filter_by(email=demo_email).first()
    if user:
        return user

    user = User(
        name="Aarav Sharma",
        email=demo_email,
        academic_program="B.Tech Computer Science & Engineering",
        semester="Semester 5",
        daily_target_hours=5.0,
        preferred_study_time="evening",
        learning_style="balanced",
    )
    user.set_password("Study@123")
    db.session.add(user)
    db.session.flush()
    seed_sample_data_for_user(user, clear_existing=False)
    return user
