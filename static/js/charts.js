/**
 * Chart.js rendering helpers for StudyPulse AI.
 */
const chartRegistry = {};

function renderChart(canvasId, config) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || typeof Chart === "undefined") return;
  if (chartRegistry[canvasId]) {
    chartRegistry[canvasId].destroy();
  }
  chartRegistry[canvasId] = new Chart(canvas.getContext("2d"), config);
}

function tierColor(classification) {
  if (classification === "Strong") return "#10b981";
  if (classification === "Weak") return "#ef4444";
  return "#3b82f6";
}

function renderDashboardCharts(data) {
  const subjects = data.subjects || [];
  renderChart("dash-subjects-chart", {
    type: "bar",
    data: {
      labels: subjects.map((s) => s.code || s.name.slice(0, 14)),
      datasets: [
        {
          label: "Score (%)",
          data: subjects.map((s) => s.percentage),
          backgroundColor: subjects.map((s) => tierColor(s.classification)),
          borderRadius: 8,
          maxBarThickness: 42,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, max: 100, ticks: { callback: (v) => `${v}%` } },
        x: { grid: { display: false } },
      },
    },
  });

  const counts = data.classification_counts || { Strong: 0, Average: 0, Weak: 0 };
  renderChart("dash-tier-chart", {
    type: "doughnut",
    data: {
      labels: ["Strong", "Average", "Weak"],
      datasets: [
        {
          data: [counts.Strong || 0, counts.Average || 0, counts.Weak || 0],
          backgroundColor: ["#10b981", "#3b82f6", "#ef4444"],
          borderWidth: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "66%",
      plugins: { legend: { position: "bottom" } },
    },
  });
}

function renderPerformanceCharts(data) {
  const subjects = data.subjects || [];
  renderChart("perf-comparison-chart", {
    type: "bar",
    data: {
      labels: subjects.map((s) => s.code || s.name.slice(0, 12)),
      datasets: [
        {
          label: "Previous (%)",
          data: subjects.map((s) => s.previous_percentage),
          backgroundColor: "#cbd5e1",
          borderRadius: 6,
        },
        {
          label: "Current (%)",
          data: subjects.map((s) => s.percentage),
          backgroundColor: "#2563eb",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { beginAtZero: true, max: 100 } },
    },
  });

  renderChart("perf-radar-chart", {
    type: "radar",
    data: {
      labels: subjects.map((s) => s.code || s.name.slice(0, 12)),
      datasets: [
        {
          label: "Score %",
          data: subjects.map((s) => s.percentage),
          borderColor: "#2563eb",
          backgroundColor: "rgba(37, 99, 235, 0.16)",
          borderWidth: 2,
        },
        {
          label: "Topic Completion %",
          data: subjects.map((s) => s.completion_pct),
          borderColor: "#7c3aed",
          backgroundColor: "rgba(124, 58, 237, 0.14)",
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { r: { suggestedMin: 0, suggestedMax: 100 } },
    },
  });

  // Historical score trend chart across assessments
  const assessments = data.assessments || [];
  const palette = ["#2563eb", "#7c3aed", "#10b981", "#f59e0b", "#ef4444", "#06b6d4"];
  const uniqueDates = [...new Set(assessments.map((a) => a.recorded_at))].sort();
  const bySubject = {};
  assessments.forEach((a) => {
    if (!bySubject[a.subject_name]) bySubject[a.subject_name] = {};
    bySubject[a.subject_name][a.recorded_at] = a.percentage;
  });

  const lineDatasets = Object.entries(bySubject).map(([name, dateMap], idx) => ({
    label: name,
    data: uniqueDates.map((d) => (dateMap[d] !== undefined ? dateMap[d] : null)),
    borderColor: palette[idx % palette.length],
    backgroundColor: palette[idx % palette.length],
    spanGaps: true,
    tension: 0.3,
  }));

  renderChart("perf-trend-chart", {
    type: "line",
    data: { labels: uniqueDates, datasets: lineDatasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { min: 20, max: 100, ticks: { callback: (v) => `${v}%` } } },
    },
  });
}

function renderRecommendationsCharts(bundle) {
  const recs = bundle.recommendations || [];
  renderChart("rec-hours-chart", {
    type: "bar",
    data: {
      labels: recs.map((r) => r.subject_code || r.subject_name.slice(0, 14)),
      datasets: [
        {
          label: "Recommended Daily Hours",
          data: recs.map((r) => r.recommended_daily_hours),
          backgroundColor: recs.map((r) => tierColor(r.classification)),
          borderRadius: 8,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, title: { display: true, text: "Hours / Day" } } },
    },
  });

  renderChart("rec-projection-chart", {
    type: "bar",
    data: {
      labels: recs.map((r) => r.subject_code || r.subject_name.slice(0, 14)),
      datasets: [
        {
          label: "Current %",
          data: recs.map((r) => r.percentage),
          backgroundColor: "#94a3b8",
          borderRadius: 6,
        },
        {
          label: "Projected 2-Week %",
          data: recs.map((r) => r.projected_score_2w),
          backgroundColor: "#7c3aed",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { beginAtZero: true, max: 100 } },
    },
  });
}

function renderProgressCharts(data) {
  const daily = data.daily_series || [];
  renderChart("prog-daily-chart", {
    type: "bar",
    data: {
      labels: daily.map((d) => d.label),
      datasets: [
        {
          label: "Hours Studied",
          data: daily.map((d) => d.hours),
          backgroundColor: "#2563eb",
          borderRadius: 8,
          maxBarThickness: 38,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, title: { display: true, text: "Hours" } } },
    },
  });

  const ts = data.topics_summary || { completed: 0, pending: 0 };
  renderChart("prog-topics-chart", {
    type: "doughnut",
    data: {
      labels: ["Completed Topics", "Pending Topics"],
      datasets: [
        {
          data: [ts.completed || 0, ts.pending || 0],
          backgroundColor: ["#7c3aed", "#e2e8f0"],
          borderWidth: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "68%",
      plugins: { legend: { position: "bottom" } },
    },
  });
}
