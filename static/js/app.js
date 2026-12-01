/**
 * StudyPulse AI — Frontend SPA Controller for all 8 pages.
 */
const PAGE_META = {
  dashboard: ["Student Dashboard", "Overview of academic standing, study hours, and today's schedule"],
  performance: ["Performance Analysis", "Add subjects, record test scores, and explore ML strength tiers"],
  planner: ["Study Planner", "Dynamic weekly timetable with breaks, revision blocks & learning targets"],
  recommendations: ["AI Recommendations", "Scikit-learn prioritized daily hours, revision queue & score projections"],
  progress: ["Progress Tracking", "Log daily sessions, track streaks, syllabus completion & weekly reports"],
  assistant: ["AI Chat Assistant", "Ask personalized questions grounded in your stored academic data"],
  settings: ["Profile & Settings", "Customize study preferences, security, and sample dataset options"],
};

const state = {
  user: null,
  currentPage: "dashboard",
  subjects: [],
  perfFilter: "All",
  scheduleData: null,
};

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3400);
}

function openModal(id) {
  document.getElementById(id).classList.remove("hidden");
}

function closeModal(id) {
  document.getElementById(id).classList.add("hidden");
}

function badgeClassForTier(tier) {
  if (tier === "Strong") return "badge-strong";
  if (tier === "Weak") return "badge-weak";
  return "badge-average";
}

function formatChatMarkdown(text) {
  const safe = escapeHtml(text);
  const lines = safe.split("\n");
  let html = "";
  let inList = false;

  for (const rawLine of lines) {
    const line = rawLine
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/\*(.+?)\*/g, "<em>$1</em>");

    if (line.trim().startsWith("- ")) {
      if (!inList) {
        html += "<ul>";
        inList = true;
      }
      html += `<li>${line.trim().slice(2)}</li>`;
    } else {
      if (inList) {
        html += "</ul>";
        inList = false;
      }
      if (line.trim()) {
        html += `<p>${line}</p>`;
      }
    }
  }
  if (inList) html += "</ul>";
  return html || "<p></p>";
}

function updateSidebarUser(user) {
  state.user = user;
  const initials = (user.name || "ST")
    .split(" ")
    .map((w) => w[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
  document.getElementById("sidebar-avatar").textContent = initials;
  document.getElementById("sidebar-user-name").textContent = user.name;
  document.getElementById("sidebar-user-program").textContent = `${user.academic_program} · ${user.semester}`;
}

function showAuthScreen() {
  document.getElementById("auth-view").classList.remove("hidden");
  document.getElementById("app-shell").classList.add("hidden");
}

function showAppShell() {
  document.getElementById("auth-view").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");
}

async function navigateTo(pageName) {
  if (!PAGE_META[pageName]) pageName = "dashboard";
  state.currentPage = pageName;

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.page === pageName);
  });
  document.querySelectorAll(".page-view").forEach((sec) => {
    sec.classList.toggle("hidden", sec.id !== `page-${pageName}`);
  });

  const [title, subtitle] = PAGE_META[pageName];
  document.getElementById("page-title").textContent = title;
  document.getElementById("page-subtitle").textContent = subtitle;

  // Close mobile drawer if open
  document.getElementById("sidebar").classList.remove("open");
  document.getElementById("sidebar-backdrop").classList.add("hidden");

  await loadPageData(pageName);
}

async function loadPageData(pageName) {
  try {
    if (pageName === "dashboard") await loadDashboard();
    else if (pageName === "performance") await loadPerformance();
    else if (pageName === "planner") await loadPlanner();
    else if (pageName === "recommendations") await loadRecommendations();
    else if (pageName === "progress") await loadProgress();
    else if (pageName === "assistant") await loadChatHistory();
    else if (pageName === "settings") loadSettingsForm();
  } catch (err) {
    if (err.status === 401) {
      showAuthScreen();
      return;
    }
    showToast(err.message, "error");
  }
}

/* ---------------- 2. DASHBOARD ---------------- */
async function loadDashboard() {
  const data = await api.get("/dashboard");
  updateSidebarUser(data.user);
  state.subjects = data.subjects || [];
  const k = data.kpis;

  document.getElementById("topbar-streak").textContent = `${k.streak_days}d Streak`;

  const trendClass = k.overall_trend_delta > 0 ? "up" : k.overall_trend_delta < 0 ? "down" : "";
  const trendSign = k.overall_trend_delta > 0 ? "+" : "";

  document.getElementById("dashboard-kpis").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Total Subjects</div>
      <div class="kpi-value">${k.total_subjects}</div>
      <div class="kpi-meta">${data.classification_counts.Weak} Weak · ${data.classification_counts.Strong} Strong</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Overall Performance</div>
      <div class="kpi-value">${escapeHtml(k.overall_grade)}</div>
      <div class="kpi-meta">${escapeHtml(k.performance_status)}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Average Percentage</div>
      <div class="kpi-value">${k.average_percentage}%</div>
      <div class="kpi-meta ${trendClass}">${trendSign}${k.overall_trend_delta}% vs previous</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Daily Study Hours</div>
      <div class="kpi-value">${k.actual_daily_hours}h <span class="muted">/ ${k.target_daily_hours}h</span></div>
      <div class="kpi-meta">7-day logged daily avg</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Study Plan Completion</div>
      <div class="kpi-value">${k.plan_completion_pct}%</div>
      <div class="kpi-meta">${k.completed_sessions}/${k.total_sessions} sessions done</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Upcoming Revisions</div>
      <div class="kpi-value">${k.upcoming_revision_count}</div>
      <div class="kpi-meta">${data.revision_queue.length} urgent topics</div>
    </div>
  `;

  renderDashboardCharts(data);

  document.getElementById("dash-insights-list").innerHTML = (data.insights || [])
    .map((txt) => `<div class="insight-item">${escapeHtml(txt)}</div>`)
    .join("");

  document.getElementById("dash-today-label").textContent = data.today_day;
  const todayEl = document.getElementById("dash-today-slots");
  if (!data.today_slots.length) {
    todayEl.innerHTML = `<p class="muted">No sessions scheduled for ${escapeHtml(data.today_day)}. Visit Study Planner to generate your timetable.</p>`;
  } else {
    todayEl.innerHTML = data.today_slots
      .map(
        (slot) => `
      <div class="slot-item ${slot.is_completed ? "completed" : ""}">
        <input type="checkbox" class="slot-checkbox" data-toggle-slot="${slot.id}" ${slot.is_completed ? "checked" : ""} />
        <div class="slot-main">
          <div class="slot-top-row">
            <span class="slot-subject">${escapeHtml(slot.subject_name)}</span>
            <span class="badge badge-${escapeHtml(slot.session_type)}">${escapeHtml(slot.session_type)}</span>
          </div>
          <div class="slot-topic">${escapeHtml(slot.topic)}</div>
          <div class="slot-meta">${escapeHtml(slot.start_time)} – ${escapeHtml(slot.end_time)} · ${slot.duration_minutes}m + ${slot.break_minutes}m break</div>
        </div>
      </div>`
      )
      .join("");
  }

  const revEl = document.getElementById("dash-revisions-list");
  if (!data.revision_queue.length) {
    revEl.innerHTML = `<p class="muted">All topics look healthy! Mark difficult topics in Performance Analysis to prioritize them.</p>`;
  } else {
    revEl.innerHTML = data.revision_queue
      .map(
        (rev) => `
      <div class="revision-item">
        <div>
          <strong>${escapeHtml(rev.topic)}</strong>
          <span>${escapeHtml(rev.subject_name)} · Suggested ${rev.suggested_minutes} mins</span>
        </div>
        <span class="badge ${rev.urgency === "High" ? "badge-weak" : "badge-average"}">${escapeHtml(rev.urgency)}</span>
      </div>`
      )
      .join("");
  }
}

/* ---------------- 3. PERFORMANCE ANALYSIS ---------------- */
async function loadPerformance() {
  const data = await api.get("/performance");
  state.subjects = data.subjects || [];
  renderPerformanceCharts(data);
  renderSubjectCards();
}

function renderSubjectCards() {
  const container = document.getElementById("perf-subject-cards");
  const filtered =
    state.perfFilter === "All"
      ? state.subjects
      : state.subjects.filter((s) => s.classification === state.perfFilter);

  if (!filtered.length) {
    container.innerHTML = `<div class="card"><p class="muted">No subjects match this filter yet. Click "+ Add Subject" to add one.</p></div>`;
    return;
  }

  container.innerHTML = filtered
    .map((s) => {
      const trendSign = s.trend_delta > 0 ? "+" : "";
      const trendCls = s.trend_delta > 0 ? "up" : s.trend_delta < 0 ? "down" : "";
      const diffChips = (s.difficult_topics || [])
        .map((t) => `<span class="topic-chip difficult">! ${escapeHtml(t)}</span>`)
        .join("");
      const doneChips = (s.completed_topics || [])
        .slice(0, 3)
        .map((t) => `<span class="topic-chip done">&#10003; ${escapeHtml(t)}</span>`)
        .join("");

      return `
      <article class="subject-card">
        <div class="subj-card-top">
          <div>
            <div class="subj-code">${escapeHtml(s.code || "SUBJ")}</div>
            <div class="subj-title">${escapeHtml(s.name)}</div>
          </div>
          <span class="badge ${badgeClassForTier(s.classification)}">${escapeHtml(s.classification)}</span>
        </div>
        <div class="subj-score-row">
          <div>
            <span class="subj-pct">${s.percentage}%</span>
            <span class="muted">(${s.score}/${s.total_marks})</span>
          </div>
          <span class="subj-trend ${trendCls}">${trendSign}${s.trend_delta}% vs prev (${s.previous_percentage}%)</span>
        </div>
        <div>
          <div class="topic-bar-head"><span>Syllabus Progress</span><span>${s.completed_count}/${s.total_topics} (${s.completion_pct}%)</span></div>
          <div class="progress-track"><div class="progress-fill" style="width:${s.completion_pct}%"></div></div>
        </div>
        <div class="topic-chips">${diffChips}${doneChips}</div>
        <div class="muted">ML Priority Score: <strong>${s.priority_score}/100</strong> · Projected Next: <strong>${s.projected_next_score}%</strong></div>
        <div class="subj-card-actions">
          <button type="button" class="btn btn-soft btn-sm" data-edit-subject="${s.id}">Edit</button>
          <button type="button" class="btn btn-danger-ghost btn-sm" data-delete-subject="${s.id}">Delete</button>
        </div>
      </article>`;
    })
    .join("");
}

/* ---------------- 4. STUDY PLANNER ---------------- */
async function loadPlanner() {
  const [sched, perf] = await Promise.all([api.get("/schedule"), api.get("/performance")]);
  state.scheduleData = sched;
  state.subjects = perf.subjects || [];

  if (state.user) {
    document.getElementById("plan-hours").value = state.user.daily_target_hours;
    document.getElementById("plan-time").value = state.user.preferred_study_time;
    document.getElementById("plan-style").value = state.user.learning_style;
  }

  document.getElementById("planner-summary-bar").innerHTML = `
    <span><strong>Weekly Completion:</strong> ${sched.completion_pct}% (${sched.completed_count}/${sched.total_count} sessions)</span>
    <span><strong>Daily Target:</strong> ${state.user?.daily_target_hours || 5} hrs/day</span>
    <span><strong>Focus Order:</strong> Weak subjects prioritized first with structured breaks &amp; revision blocks</span>
  `;

  const todayName = new Date().toLocaleDateString("en-US", { weekday: "long" });
  const daysGrid = document.getElementById("planner-days-grid");
  const dayNames = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

  daysGrid.innerHTML = dayNames
    .map((day) => {
      const slots = sched.days[day] || [];
      const target = sched.daily_targets[day] || { total_hours: 0, target_summary: "No sessions" };
      const isToday = day === todayName;

      const slotsHtml = slots.length
        ? slots
            .map(
              (sl) => `
          <div class="slot-item ${sl.is_completed ? "completed" : ""}">
            <input type="checkbox" class="slot-checkbox" data-toggle-slot="${sl.id}" ${sl.is_completed ? "checked" : ""} />
            <div class="slot-main">
              <div class="slot-top-row">
                <span class="slot-subject">${escapeHtml(sl.subject_name)}</span>
                <span class="badge badge-${escapeHtml(sl.session_type)}">${escapeHtml(sl.session_type)}</span>
              </div>
              <div class="slot-topic">${escapeHtml(sl.topic)}</div>
              <div class="slot-meta">${escapeHtml(sl.start_time)} – ${escapeHtml(sl.end_time)} · ${sl.duration_minutes}m · Break ${sl.break_minutes}m</div>
              <div class="slot-meta">Target: ${escapeHtml(sl.learning_target)}</div>
              <div class="slot-actions-mini">
                <button type="button" class="btn btn-ghost btn-sm" data-edit-slot="${sl.id}">Edit</button>
                <button type="button" class="btn btn-danger-ghost btn-sm" data-delete-slot="${sl.id}">Remove</button>
              </div>
            </div>
          </div>`
            )
            .join("")
        : `<p class="muted">No study sessions for ${day}. Add one or regenerate.</p>`;

      return `
      <div class="day-card ${isToday ? "today-highlight" : ""}">
        <div class="day-card-header">
          <h4>${day} ${isToday ? '<span class="badge badge-study">Today</span>' : ""}</h4>
          <span class="muted">${target.total_hours}h planned</span>
        </div>
        <div class="day-target-box">${escapeHtml(target.target_summary)}</div>
        <div class="slot-list">${slotsHtml}</div>
      </div>`;
    })
    .join("");
}

/* ---------------- 5. AI RECOMMENDATIONS ---------------- */
async function loadRecommendations() {
  const bundle = await api.get("/recommendations");
  renderRecommendationsCharts(bundle);

  document.getElementById("rec-insights-grid").innerHTML = (bundle.insights || [])
    .map((ins) => `<div class="insight-item">${escapeHtml(ins)}</div>`)
    .join("");

  document.getElementById("rec-cards-list").innerHTML = (bundle.recommendations || [])
    .map(
      (r) => `
    <div class="rec-card">
      <div class="rec-card-top">
        <div>
          <strong>#${r.rank} ${escapeHtml(r.subject_name)}</strong>
          <span class="badge ${badgeClassForTier(r.classification)}">${escapeHtml(r.classification)} · ${escapeHtml(r.attention_level)}</span>
        </div>
        <span class="rec-hours-pill">${r.recommended_daily_hours}h / day (${r.recommended_weekly_hours}h/wk)</span>
      </div>
      <div class="muted">${escapeHtml(r.reasoning)}</div>
      <div class="muted"><strong>Strategy:</strong> ${escapeHtml(r.recommended_strategy)}</div>
      <div class="topic-chips">
        ${(r.revision_topics || []).map((t) => `<span class="topic-chip difficult">Revise: ${escapeHtml(t)}</span>`).join("")}
      </div>
    </div>`
    )
    .join("");

  const qEl = document.getElementById("rec-revision-queue");
  qEl.innerHTML = bundle.revision_queue.length
    ? bundle.revision_queue
        .map(
          (item) => `
      <div class="revision-item">
        <div>
          <strong>${escapeHtml(item.topic)}</strong>
          <span>${escapeHtml(item.subject_name)} · ${item.suggested_minutes} min session</span>
        </div>
        <span class="badge ${item.urgency === "High" ? "badge-weak" : "badge-average"}">${escapeHtml(item.urgency)}</span>
      </div>`
        )
        .join("")
    : `<p class="muted">No urgent revision topics flagged.</p>`;
}

/* ---------------- 6. PROGRESS TRACKING ---------------- */
async function loadProgress() {
  const [prog, perf] = await Promise.all([api.get("/progress"), api.get("/performance")]);
  state.subjects = perf.subjects || [];
  document.getElementById("topbar-streak").textContent = `${prog.streak_days}d Streak`;

  // Populate subject dropdown & default date
  const subjSelect = document.getElementById("log-subject");
  subjSelect.innerHTML = state.subjects
    .map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`)
    .join("");
  const dateInput = document.getElementById("log-date");
  if (!dateInput.value) dateInput.value = new Date().toISOString().slice(0, 10);

  const wr = prog.weekly_report;
  document.getElementById("report-period-label").textContent = `Period: ${wr.period}`;
  document.getElementById("weekly-report-metrics").innerHTML = `
    <div class="report-stat"><span>Study Streak</span><strong>${wr.streak_days} Days</strong></div>
    <div class="report-stat"><span>7-Day Hours</span><strong>${wr.weekly_hours_logged}h / ${wr.weekly_target_hours}h</strong></div>
    <div class="report-stat"><span>Goal Adherence</span><strong>${wr.goal_adherence_pct}%</strong></div>
    <div class="report-stat"><span>Plan Completion</span><strong>${wr.schedule_completion_pct}%</strong></div>
    <div class="report-stat"><span>Avg Academic Score</span><strong>${wr.average_score_pct}% (${wr.trend_delta >= 0 ? "+" : ""}${wr.trend_delta}%)</strong></div>
    <div class="report-stat"><span>Most Studied</span><strong>${escapeHtml(wr.top_studied_subject)}</strong></div>
  `;

  renderProgressCharts(prog);

  document.getElementById("prog-topics-breakdown").innerHTML = (prog.topics_summary.by_subject || [])
    .map(
      (s) => `
    <div class="topic-bar-row">
      <div class="topic-bar-head"><span>${escapeHtml(s.name)}</span><span>${s.completed_topics.length}/${s.total_topics} (${s.completion_pct}%)</span></div>
      <div class="progress-track"><div class="progress-fill" style="width:${s.completion_pct}%"></div></div>
    </div>`
    )
    .join("");

  const tbody = document.getElementById("study-logs-tbody");
  tbody.innerHTML = prog.logs.length
    ? prog.logs
        .map(
          (l) => `
      <tr>
        <td>${escapeHtml(l.logged_date)}</td>
        <td><strong>${escapeHtml(l.subject_name)}</strong></td>
        <td>${escapeHtml(l.topic)}</td>
        <td><span class="badge badge-${escapeHtml(l.session_type)}">${escapeHtml(l.session_type)}</span></td>
        <td>${l.duration_minutes} mins</td>
        <td class="muted">${escapeHtml(l.notes || "—")}</td>
        <td><button type="button" class="btn btn-danger-ghost btn-sm" data-delete-log="${l.id}">Delete</button></td>
      </tr>`
        )
        .join("")
    : `<tr><td colspan="7" class="muted">No study sessions logged yet.</td></tr>`;
}

/* ---------------- 7. AI CHAT ASSISTANT ---------------- */
async function loadChatHistory() {
  const data = await api.get("/chat/history");
  const box = document.getElementById("chat-messages");
  if (!data.messages.length) {
    box.innerHTML = `
      <div class="chat-bubble assistant">
        <p>Hi! I'm your <strong>AI Study Assistant</strong>. Ask me which subject to study today, how many hours to allocate, which topics need revision, or whether your scores are improving.</p>
      </div>`;
  } else {
    box.innerHTML = data.messages
      .map(
        (m) => `
      <div class="chat-bubble ${escapeHtml(m.sender)}">
        ${m.sender === "assistant" ? formatChatMarkdown(m.message) : escapeHtml(m.message)}
      </div>`
      )
      .join("");
  }
  box.scrollTop = box.scrollHeight;
}

/* ---------------- 8. PROFILE & SETTINGS ---------------- */
function loadSettingsForm() {
  if (!state.user) return;
  document.getElementById("prof-name").value = state.user.name || "";
  document.getElementById("prof-email").value = state.user.email || "";
  document.getElementById("prof-program").value = state.user.academic_program || "";
  document.getElementById("prof-semester").value = state.user.semester || "";
  document.getElementById("prof-hours").value = state.user.daily_target_hours || 5;
  document.getElementById("prof-time").value = state.user.preferred_study_time || "evening";
  document.getElementById("prof-style").value = state.user.learning_style || "balanced";
}

/* ---------------- EVENT BINDINGS ---------------- */
function bindEvents() {
  // Auth tabs
  document.querySelectorAll(".auth-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      const mode = tab.dataset.authTab;
      document.querySelectorAll(".auth-tab").forEach((t) => t.classList.toggle("active", t === tab));
      document.getElementById("login-form").classList.toggle("hidden", mode !== "login");
      document.getElementById("register-form").classList.toggle("hidden", mode !== "register");
    });
  });

  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api.post("/auth/login", {
        email: document.getElementById("login-email").value,
        password: document.getElementById("login-password").value,
      });
      updateSidebarUser(res.user);
      showAppShell();
      showToast("Welcome back!", "success");
      await navigateTo("dashboard");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("demo-login-btn").addEventListener("click", async () => {
    try {
      const res = await api.post("/auth/demo-login");
      updateSidebarUser(res.user);
      showAppShell();
      showToast("Signed in to Demo B.Tech Student account", "success");
      await navigateTo("dashboard");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("register-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api.post("/auth/register", {
        name: document.getElementById("reg-name").value,
        email: document.getElementById("reg-email").value,
        academic_program: document.getElementById("reg-program").value,
        semester: document.getElementById("reg-semester").value,
        password: document.getElementById("reg-password").value,
        load_sample: document.getElementById("reg-load-sample").checked,
      });
      updateSidebarUser(res.user);
      showAppShell();
      showToast("Account created!", "success");
      await navigateTo("dashboard");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("logout-btn").addEventListener("click", async () => {
    await api.post("/auth/logout");
    state.user = null;
    showAuthScreen();
    showToast("Signed out.");
  });

  // Navigation & mobile drawer
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => navigateTo(btn.dataset.page));
  });
  document.querySelectorAll("[data-quick-nav]").forEach((btn) => {
    btn.addEventListener("click", () => navigateTo(btn.dataset.quickNav));
  });

  document.getElementById("mobile-menu-btn").addEventListener("click", () => {
    document.getElementById("sidebar").classList.add("open");
    document.getElementById("sidebar-backdrop").classList.remove("hidden");
  });
  document.getElementById("sidebar-backdrop").addEventListener("click", () => {
    document.getElementById("sidebar").classList.remove("open");
    document.getElementById("sidebar-backdrop").classList.add("hidden");
  });

  // Close modal buttons
  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(btn.dataset.closeModal));
  });

  // Performance filter pills
  document.querySelectorAll("#perf-filter-pills .pill-btn").forEach((pill) => {
    pill.addEventListener("click", () => {
      state.perfFilter = pill.dataset.tier;
      document.querySelectorAll("#perf-filter-pills .pill-btn").forEach((p) => p.classList.toggle("active", p === pill));
      renderSubjectCards();
    });
  });

  // Open Add Subject modal
  document.getElementById("open-subject-modal-btn").addEventListener("click", () => {
    document.getElementById("subject-modal-title").textContent = "Add Subject";
    document.getElementById("subject-form").reset();
    document.getElementById("subj-id").value = "";
    document.getElementById("subj-total").value = "100";
    document.getElementById("subj-total-topics").value = "8";
    document.getElementById("subj-target").value = "85";
    openModal("subject-modal");
  });

  // Save Subject (Create / Update)
  document.getElementById("subject-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("subj-id").value;
    const score = Number(document.getElementById("subj-score").value);
    const prevRaw = document.getElementById("subj-prev").value;
    const payload = {
      name: document.getElementById("subj-name").value,
      code: document.getElementById("subj-code").value,
      score,
      total_marks: Number(document.getElementById("subj-total").value),
      previous_score: prevRaw === "" ? score : Number(prevRaw),
      total_topics: Number(document.getElementById("subj-total-topics").value),
      target_score: Number(document.getElementById("subj-target").value),
      completed_topics: document.getElementById("subj-completed").value,
      difficult_topics: document.getElementById("subj-difficult").value,
      all_topics: document.getElementById("subj-all-topics").value,
    };
    try {
      if (id) {
        await api.put(`/subjects/${id}`, payload);
        showToast("Subject updated!", "success");
      } else {
        await api.post("/subjects", payload);
        showToast("Subject added!", "success");
      }
      closeModal("subject-modal");
      await loadPerformance();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Open Record Assessment Modal
  document.getElementById("open-assessment-modal-btn").addEventListener("click", () => {
    if (!state.subjects.length) {
      showToast("Add a subject first before recording a test score.", "error");
      return;
    }
    const sel = document.getElementById("assess-subject");
    sel.innerHTML = state.subjects.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join("");
    document.getElementById("assessment-form").reset();
    document.getElementById("assess-total").value = "100";
    openModal("assessment-modal");
  });

  document.getElementById("assessment-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api.post("/assessments", {
        subject_id: Number(document.getElementById("assess-subject").value),
        title: document.getElementById("assess-title").value,
        score: Number(document.getElementById("assess-score").value),
        total_marks: Number(document.getElementById("assess-total").value),
      });
      closeModal("assessment-modal");
      showToast("Test score recorded & trends updated!", "success");
      await loadPerformance();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Regenerate AI Schedule
  document.getElementById("planner-generate-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api.post("/schedule/generate", {
        daily_target_hours: Number(document.getElementById("plan-hours").value),
        preferred_study_time: document.getElementById("plan-time").value,
        learning_style: document.getElementById("plan-style").value,
      });
      if (state.user) {
        state.user.daily_target_hours = Number(document.getElementById("plan-hours").value);
        state.user.preferred_study_time = document.getElementById("plan-time").value;
        state.user.learning_style = document.getElementById("plan-style").value;
      }
      showToast(res.message || "Schedule regenerated!", "success");
      await loadPlanner();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Open Add Schedule Slot Modal
  document.getElementById("open-add-slot-modal-btn").addEventListener("click", () => {
    if (!state.subjects.length) {
      showToast("Please add at least one subject first.", "error");
      return;
    }
    document.getElementById("slot-modal-title").textContent = "Add Study Session";
    document.getElementById("slot-form").reset();
    document.getElementById("slot-id").value = "";
    document.getElementById("slot-subject").innerHTML = state.subjects
      .map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`)
      .join("");
    document.getElementById("slot-duration").value = "60";
    document.getElementById("slot-break").value = "15";
    document.getElementById("slot-start").value = "6:00 PM";
    document.getElementById("slot-end").value = "7:00 PM";
    openModal("slot-modal");
  });

  document.getElementById("slot-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const slotId = document.getElementById("slot-id").value;
    const payload = {
      day_of_week: document.getElementById("slot-day").value,
      subject_id: Number(document.getElementById("slot-subject").value),
      topic: document.getElementById("slot-topic").value,
      start_time: document.getElementById("slot-start").value,
      end_time: document.getElementById("slot-end").value,
      duration_minutes: Number(document.getElementById("slot-duration").value),
      break_minutes: Number(document.getElementById("slot-break").value),
      session_type: document.getElementById("slot-type").value,
      learning_target: document.getElementById("slot-target").value,
    };
    try {
      if (slotId) {
        await api.put(`/schedule/${slotId}`, payload);
        showToast("Study session updated!", "success");
      } else {
        await api.post("/schedule", payload);
        showToast("Study session added!", "success");
      }
      closeModal("slot-modal");
      await loadPlanner();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Apply AI Recommendations directly to Weekly Schedule
  document.getElementById("apply-recs-schedule-btn").addEventListener("click", async () => {
    try {
      await api.post("/schedule/generate", {});
      showToast("Weekly timetable updated from AI recommendations!", "success");
      await navigateTo("planner");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Log Study Activity Form
  document.getElementById("study-log-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api.post("/progress/logs", {
        subject_id: Number(document.getElementById("log-subject").value),
        logged_date: document.getElementById("log-date").value,
        topic: document.getElementById("log-topic").value,
        duration_minutes: Number(document.getElementById("log-duration").value),
        session_type: document.getElementById("log-type").value,
        notes: document.getElementById("log-notes").value,
        mark_topic_completed: document.getElementById("log-mark-completed").checked,
      });
      document.getElementById("log-topic").value = "";
      document.getElementById("log-notes").value = "";
      document.getElementById("log-mark-completed").checked = false;
      showToast("Study session logged!", "success");
      await loadProgress();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // AI Chat Form & Quick Prompt Chips
  document.getElementById("chat-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = document.getElementById("chat-input");
    const msg = input.value.trim();
    if (!msg) return;
    input.value = "";
    await sendChatPrompt(msg);
  });

  document.querySelectorAll("#chat-quick-prompts .prompt-chip").forEach((chip) => {
    chip.addEventListener("click", () => sendChatPrompt(chip.dataset.prompt));
  });

  document.getElementById("clear-chat-btn").addEventListener("click", async () => {
    await api.del("/chat/history");
    await loadChatHistory();
    showToast("Chat cleared.");
  });

  // Profile & Settings forms
  document.getElementById("profile-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await api.put("/profile", {
        name: document.getElementById("prof-name").value,
        academic_program: document.getElementById("prof-program").value,
        semester: document.getElementById("prof-semester").value,
        daily_target_hours: Number(document.getElementById("prof-hours").value),
        preferred_study_time: document.getElementById("prof-time").value,
        learning_style: document.getElementById("prof-style").value,
      });
      updateSidebarUser(res.user);
      showToast("Profile & study preferences updated!", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("password-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api.put("/profile/password", {
        current_password: document.getElementById("pw-current").value,
        new_password: document.getElementById("pw-new").value,
      });
      document.getElementById("password-form").reset();
      showToast("Password changed successfully!", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  document.getElementById("load-sample-btn").addEventListener("click", async () => {
    try {
      await api.post("/profile/load-sample");
      showToast("Sample B.Tech academic dataset loaded!", "success");
      await navigateTo("dashboard");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  // Delegated clicks for dynamic elements
  document.body.addEventListener("click", async (e) => {
    const toggleSlot = e.target.closest("[data-toggle-slot]");
    if (toggleSlot) {
      const slotId = toggleSlot.dataset.toggleSlot;
      try {
        await api.post(`/schedule/${slotId}/toggle`, { log_activity: true });
        await loadPageData(state.currentPage);
      } catch (err) {
        showToast(err.message, "error");
      }
      return;
    }

    const editSubjBtn = e.target.closest("[data-edit-subject]");
    if (editSubjBtn) {
      const sid = Number(editSubjBtn.dataset.editSubject);
      const subj = state.subjects.find((s) => s.id === sid);
      if (!subj) return;
      document.getElementById("subject-modal-title").textContent = `Edit ${subj.name}`;
      document.getElementById("subj-id").value = subj.id;
      document.getElementById("subj-name").value = subj.name;
      document.getElementById("subj-code").value = subj.code || "";
      document.getElementById("subj-score").value = subj.score;
      document.getElementById("subj-total").value = subj.total_marks;
      document.getElementById("subj-prev").value = subj.previous_score;
      document.getElementById("subj-total-topics").value = subj.total_topics;
      document.getElementById("subj-target").value = subj.target_score;
      document.getElementById("subj-completed").value = (subj.completed_topics || []).join(", ");
      document.getElementById("subj-difficult").value = (subj.difficult_topics || []).join(", ");
      document.getElementById("subj-all-topics").value = (subj.all_topics || []).join(", ");
      openModal("subject-modal");
      return;
    }

    const delSubjBtn = e.target.closest("[data-delete-subject]");
    if (delSubjBtn) {
      const sid = delSubjBtn.dataset.deleteSubject;
      try {
        await api.del(`/subjects/${sid}`);
        showToast("Subject removed.");
        await loadPerformance();
      } catch (err) {
        showToast(err.message, "error");
      }
      return;
    }

    const editSlotBtn = e.target.closest("[data-edit-slot]");
    if (editSlotBtn) {
      const slotId = Number(editSlotBtn.dataset.editSlot);
      const slot = (state.scheduleData?.slots || []).find((s) => s.id === slotId);
      if (!slot) return;
      document.getElementById("slot-modal-title").textContent = "Edit Study Session";
      document.getElementById("slot-id").value = slot.id;
      document.getElementById("slot-subject").innerHTML = state.subjects
        .map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`)
        .join("");
      document.getElementById("slot-day").value = slot.day_of_week;
      document.getElementById("slot-subject").value = slot.subject_id;
      document.getElementById("slot-topic").value = slot.topic;
      document.getElementById("slot-start").value = slot.start_time;
      document.getElementById("slot-end").value = slot.end_time;
      document.getElementById("slot-duration").value = slot.duration_minutes;
      document.getElementById("slot-break").value = slot.break_minutes;
      document.getElementById("slot-type").value = slot.session_type;
      document.getElementById("slot-target").value = slot.learning_target;
      openModal("slot-modal");
      return;
    }

    const delSlotBtn = e.target.closest("[data-delete-slot]");
    if (delSlotBtn) {
      try {
        await api.del(`/schedule/${delSlotBtn.dataset.deleteSlot}`);
        showToast("Session deleted.");
        await loadPlanner();
      } catch (err) {
        showToast(err.message, "error");
      }
      return;
    }

    const delLogBtn = e.target.closest("[data-delete-log]");
    if (delLogBtn) {
      try {
        await api.del(`/progress/logs/${delLogBtn.dataset.deleteLog}`);
        showToast("Study log deleted.");
        await loadProgress();
      } catch (err) {
        showToast(err.message, "error");
      }
    }
  });
}

async function sendChatPrompt(message) {
  const box = document.getElementById("chat-messages");
  const userDiv = document.createElement("div");
  userDiv.className = "chat-bubble user";
  userDiv.textContent = message;
  box.appendChild(userDiv);

  const typingDiv = document.createElement("div");
  typingDiv.className = "chat-bubble assistant";
  typingDiv.innerHTML = `<span class="muted">Analyzing your academic data...</span>`;
  box.appendChild(typingDiv);
  box.scrollTop = box.scrollHeight;

  try {
    const res = await api.post("/chat", { message });
    typingDiv.innerHTML = formatChatMarkdown(res.assistant_message.message);
    box.scrollTop = box.scrollHeight;
  } catch (err) {
    typingDiv.innerHTML = `<span style="color:var(--red)">${escapeHtml(err.message)}</span>`;
  }
}

/* ---------------- BOOTSTRAP ---------------- */
async function init() {
  bindEvents();
  try {
    const sessionState = await api.get("/auth/me");
    if (sessionState.authenticated && sessionState.user) {
      updateSidebarUser(sessionState.user);
      showAppShell();
      await navigateTo("dashboard");
    } else {
      showAuthScreen();
    }
  } catch (err) {
    showAuthScreen();
  }
}

document.addEventListener("DOMContentLoaded", init);
