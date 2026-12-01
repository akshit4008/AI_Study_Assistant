# StudyPulse AI — AI-Based Study Assistant

A complete, modern, responsive educational SaaS web application built for students to analyze academic performance, classify strong/average/weak subjects using Machine Learning, generate personalized weekly study timetables, track daily study progress and streaks, and interact with a data-backed AI Study Assistant.

---

## 1. Key Features (8 Complete Pages)

1. **Login / Registration & Demo Access**
   - Secure password hashing (`werkzeug.security`) and session-based authentication.
   - One-click **Demo Student Login** (`aarav.sharma@btech.edu` / `Study@123`) pre-seeded with realistic B.Tech Computer Science academic records.
2. **Student Dashboard**
   - Live KPI cards: Total Subjects, Overall Grade & Status, Average Percentage & Trend Delta, Daily Study Hours vs Target, Study Plan Completion %, and Upcoming Revision Sessions.
   - Interactive Chart.js **Subject Performance Bar Chart** (color-coded by ML strength tier) and **Subject Tier Distribution Doughnut**.
   - Interactive **Today's Study Schedule** checklist & **AI Insights**.
3. **Performance Analysis**
   - Add, edit, and delete subjects with test scores, total marks, previous scores, completed topics, and difficult topics.
   - Record new assessments/quizzes over time (`POST /api/assessments`) to update historical progression.
   - Interactive **Current vs Previous Bar Chart**, **Multi-Subject Mastery Radar Chart**, and **Historical Score Progression Line Chart**.
   - Filterable subject cards (`All`, `Weak`, `Average`, `Strong`) showing ML Priority Score & Projected Next Score.
4. **Personalized Study Planner**
   - Dynamically generates a **7-day weekly timetable** (`Monday`–`Sunday`) with subject name, topic, start/end timings, duration, **break timings**, session type (`study`, `revision`, `practice`), and **daily learning targets**.
   - Customize daily target hours, preferred study window (`Morning`, `Afternoon`, `Evening`, `Flexible`), and session rhythm (`Balanced`, `Pomodoro`, `Deep Work`).
   - Edit/add/remove individual sessions and check off completed blocks.
5. **AI Recommendations**
   - Powered by `ai_engine/` (separated cleanly from frontend & Flask routes).
   - Allocates daily study hours proportionally to each subject's ML Priority Need Score, prioritizing weak and declining subjects.
   - Builds an urgency-ranked **Revision Queue** from difficult & pending topics, plus a **2-Week Score Uplift Projection** chart.
   - One-click **"Apply to Weekly Schedule"**.
6. **Progress Tracking**
   - Log daily study sessions (`Study`, `Revision`, `Practice`) and optionally mark syllabus topics as completed.
   - Automatic **Study Streak** calculation, **7-Day Study Hours Bar Chart**, **Completed vs Pending Topics Doughnut**, subject-wise syllabus completion bars, and **Weekly Performance Report** with CSV & JSON export.
7. **AI Chat Assistant**
   - Conversational study assistant grounded in the student's live stored database metrics, ML classification, schedule, and study logs.
   - Answers queries such as:
     - *"Which subject should I study today?"*
     - *"How many hours should I study mathematics?"*
     - *"Which topics require more revision?"*
     - *"Am I improving compared to my previous test?"*
8. **Profile & Settings**
   - Update student program, semester, daily study goal, preferred study window, and learning style.
   - Change password, reload/reset the sample B.Tech dataset, and export academic reports.

---

## 2. Technology Stack

| Layer | Technology |
|---|---|
| **Frontend** | HTML5, CSS3 (Custom Educational SaaS Design System), Modular JavaScript (`api.js`, `charts.js`, `app.js`), Chart.js 4.4.7 |
| **Backend** | Python 3.12, Flask 3.1, Flask-SQLAlchemy 3.1, Werkzeug Security |
| **Database** | SQLite (zero-config default) + full **MySQL 8.0+** support via `PyMySQL` & `database/mysql_schema.sql` |
| **AI / ML** | Python, Pandas, NumPy, Scikit-learn (`RandomForestClassifier`, `StandardScaler`, `LinearRegression`) |
| **Testing** | Pytest (unit tests for AI/ML engine + end-to-end Flask API integration tests) |

---

## 3. Project Structure

```text
AXIT_PROJECT1/
├── app.py                      # Flask application factory & entrypoint
├── config.py                   # Configuration (SQLite default + MySQL DATABASE_URL)
├── requirements.txt            # Python dependencies
├── pytest.ini                  # Pytest configuration
├── .env.example                # Environment variable template
├── database/
│   ├── __init__.py             # SQLAlchemy db instance
│   ├── models.py               # ORM models: User, Subject, AssessmentHistory, StudySchedule, StudyLog, ChatMessage
│   ├── mysql_schema.sql        # MySQL 8.0+ DDL script
│   └── seed.py                 # B.Tech CS sample dataset & demo account seeder
├── ai_engine/
│   ├── __init__.py
│   ├── analyzer.py             # Pandas/NumPy/Scikit-learn classifier, trend regression, priority scoring
│   ├── recommender.py          # Daily hour allocation, revision queue & 2-week score projection
│   ├── scheduler.py            # Dynamic 7-day timetable generator with breaks & daily targets
│   └── chatbot.py              # Context-aware AI Study Assistant engine
├── routes/
│   ├── __init__.py             # Blueprint registration
│   ├── helpers.py              # Auth guard, input validation, streak calculator
│   ├── auth.py                 # Auth, registration, demo login, profile & settings APIs
│   ├── academic.py             # Dashboard, performance analysis, subjects & assessments CRUD
│   ├── planner.py              # Recommendations & dynamic weekly schedule APIs
│   ├── progress.py             # Daily study logs, weekly report, CSV/JSON export
│   └── assistant.py            # AI chat assistant & persisted chat history
├── templates/
│   └── index.html              # Responsive SaaS application shell & modals
├── static/
│   ├── vendor/chart.umd.min.js # Local Chart.js bundle (works offline)
│   ├── css/styles.css          # Light SaaS theme with blue/purple accents
│   └── js/
│       ├── api.js              # Fetch API client
│       ├── charts.js           # Chart.js renderers
│       └── app.js              # Frontend state, routing, modals & interactions
├── tests/
│   ├── test_ai_engine.py       # AI/ML engine unit tests
│   └── test_api.py             # Flask API integration tests
└── docs/
    └── screenshots/            # Application screenshots
```

---

## 4. AI / ML Architecture (`ai_engine/`)

The recommendation and analytics logic is completely decoupled from the frontend and Flask HTTP handlers:

1. **`AcademicAnalyzer` (`ai_engine/analyzer.py`)**
   - Uses **Pandas** and **NumPy** to normalize scores, compute topic completion ratios, difficulty density, and score deltas.
   - Uses **Scikit-learn** `RandomForestClassifier` + `StandardScaler` on feature vectors `[percentage, trend_delta, completion_ratio, difficulty_ratio]` alongside transparent academic thresholds to classify each subject as **Strong**, **Average**, or **Weak**.
   - Uses **Scikit-learn** `LinearRegression` across `AssessmentHistory` points to calculate historical slope and forecast the next assessment score.
   - Computes a composite **Priority Need Score (0–100)** combining score deficit, declining trend penalty, difficult topic density, and pending syllabus ratio.
2. **`StudyRecommender` (`ai_engine/recommender.py`)**
   - Distributes the student's `daily_target_hours` proportionally to priority weights (boosting Weak and under-logged subjects).
   - Generates a ranked **Revision Queue** and 2-week projected score improvements.
3. **`StudyScheduler` (`ai_engine/scheduler.py`)**
   - Builds a 7-day timetable tailored to `preferred_study_time` and `learning_style` (`Pomodoro`, `Balanced`, `Deep Work`), inserting structured breaks and explicit daily learning targets.
4. **`StudyAssistantBot` (`ai_engine/chatbot.py`)**
   - Resolves subject names/aliases (e.g., `"math"` -> `Engineering Mathematics III`) and answers questions directly from the student's live database state.

---

## 5. Installation & Execution Instructions

### Prerequisites
- Python 3.10+ (tested on Python 3.12.1)
- *(Optional)* MySQL 8.0+ if you want to connect to a MySQL server instead of the built-in zero-config SQLite database.

### Step 1: Create & Activate Virtual Environment
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Step 2: (Optional) Configure MySQL Database
By default, the application uses a local SQLite database (`study_assistant.db`) automatically.  
To use **MySQL** instead:
1. Run `database/mysql_schema.sql` in your MySQL server:
   ```bash
   mysql -u root -p < database/mysql_schema.sql
   ```
2. Copy `.env.example` to `.env` and set `DATABASE_URL`:
   ```env
   DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/ai_study_assistant
   ```

### Step 3: Run the Application
```bash
python app.py
```
Open **http://127.0.0.1:5000** in your browser.  
Click **"Launch Demo Student (Aarav Sharma · B.Tech CS)"** to explore immediately with sample data, or register a new student account.

### Step 4: Run Automated Tests
```bash
python -m pytest -v
```

---

## 6. Application Screenshots

| Login / Registration | Student Dashboard |
|---|---|
| ![Login](docs/screenshots/01_login.png) | ![Dashboard](docs/screenshots/02_dashboard.png) |

| Performance Analysis | Study Planner |
|---|---|
| ![Performance](docs/screenshots/03_performance.png) | ![Study Planner](docs/screenshots/04_study_planner.png) |

| AI Recommendations | Progress Tracking |
|---|---|
| ![AI Recommendations](docs/screenshots/05_ai_recommendations.png) | ![Progress Tracking](docs/screenshots/06_progress_tracking.png) |

| AI Chat Assistant | Profile & Settings |
|---|---|
| ![AI Chat Assistant](docs/screenshots/07_ai_assistant.png) | ![Profile & Settings](docs/screenshots/08_profile_settings.png) |
