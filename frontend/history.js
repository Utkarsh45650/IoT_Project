const usernameDisplay = document.getElementById("usernameDisplay");
const readingStatusEl = document.getElementById("readingStatus");
const summaryCountEl = document.getElementById("summaryCount");
const summaryHrAvgEl = document.getElementById("summaryHrAvg");
const summarySpo2AvgEl = document.getElementById("summarySpo2Avg");
const summaryTempAvgEl = document.getElementById("summaryTempAvg");
const summaryHrRangeEl = document.getElementById("summaryHrRange");
const summarySpo2RangeEl = document.getElementById("summarySpo2Range");
const summaryTempRangeEl = document.getElementById("summaryTempRange");
const trendChartEl = document.getElementById("trendChart");
const trendNoteEl = document.getElementById("trendNote");
const recordsListEl = document.getElementById("recordsList");
const logoutBtn = document.getElementById("logoutBtn");

let dashboardReadings = [];
let historyUser = null;

logoutBtn.addEventListener("click", handleLogout);
checkCurrentUser();

async function checkCurrentUser() {
  try {
    const response = await fetch("/api/auth/current");
    const data = await response.json();
    if (!data.logged_in) {
      window.location.href = "/login";
      return;
    }

    historyUser = { username: data.username, user_id: data.user_id };
    usernameDisplay.textContent = historyUser.username;
    await loadHistory();
  } catch (_err) {
    window.location.href = "/login";
  }
}

async function loadHistory() {
  try {
    const response = await fetch("/api/dashboard/data", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    if (!data.ok) throw new Error(data.error || "Unable to load history data");

    dashboardReadings = data.readings || [];
    renderSummary(data.summary);
    renderRecords(dashboardReadings);
  } catch (err) {
    readingStatusEl.textContent = "Offline";
    readingStatusEl.className = "pill danger";
    trendNoteEl.textContent = `Unable to load history: ${String(err)}`;
  }
}

function renderSummary(summary) {
  const count = summary?.count || 0;
  const hr = summary?.heart_rate || {};
  const spo2 = summary?.spo2 || {};
  const temp = summary?.temperature_c || {};

  summaryCountEl.textContent = count;
  summaryHrAvgEl.textContent = formatStat(hr.avg, "bpm");
  summarySpo2AvgEl.textContent = formatStat(spo2.avg, "%");
  summaryTempAvgEl.textContent = formatStat(temp.avg, "°C");
  summaryHrRangeEl.textContent = formatRange(hr.min, hr.max, "bpm");
  summarySpo2RangeEl.textContent = formatRange(spo2.min, spo2.max, "%");
  summaryTempRangeEl.textContent = formatRange(temp.min, temp.max, "°C");
  readingStatusEl.textContent = count > 0 ? "Healthy history" : "No records";
  readingStatusEl.className = `pill ${count > 0 ? "success" : "soft"}`;
  trendNoteEl.textContent = count > 0 ? "Use the chart and records below to observe changes over time." : "Save a reading on the dashboard to build history.";
  drawTrendChart(dashboardReadings);
}

function renderRecords(readings) {
  if (!readings.length) {
    recordsListEl.innerHTML = '<div class="empty-state">No saved readings yet.</div>';
    return;
  }

  const sorted = [...readings].sort((a, b) => String(b.timestamp).localeCompare(String(a.timestamp)));
  recordsListEl.innerHTML = sorted
    .map((reading) => {
      const ts = reading.timestamp ? new Date(reading.timestamp).toLocaleString() : "-";
      return `
        <article class="record-row">
          <div>
            <strong>${ts}</strong>
            <p>HR ${displayValue(reading.heart_rate, "bpm")} | SpO2 ${displayValue(reading.spo2, "%")} | Temp ${displayValue(reading.temperature_c, "°C")}</p>
          </div>
        </article>
      `;
    })
    .join("");
}

function drawTrendChart(readings) {
  const sorted = [...readings].filter(Boolean).sort((a, b) => String(a.timestamp).localeCompare(String(b.timestamp)));
  const width = 700;
  const height = 280;
  const pad = 28;
  const innerWidth = width - pad * 2;
  const innerHeight = height - pad * 2;

  if (!sorted.length) {
    trendChartEl.innerHTML = '<text x="50%" y="50%" text-anchor="middle" fill="#9fb0c9">No readings yet</text>';
    return;
  }

  const metrics = [
    { key: "heart_rate", min: 40, max: 180, color: "#60a5fa", label: "HR" },
    { key: "spo2", min: 80, max: 100, color: "#38d39f", label: "SpO2" },
    { key: "temperature_c", min: 35, max: 40, color: "#fbbf24", label: "Temp" },
  ];

  const lines = metrics.map((metric) => {
    const points = sorted
      .map((reading, index) => {
        const value = reading[metric.key];
        if (value == null) return null;
        const x = sorted.length === 1 ? pad + innerWidth / 2 : pad + (index / (sorted.length - 1)) * innerWidth;
        const normalized = clamp((Number(value) - metric.min) / (metric.max - metric.min), 0, 1);
        const y = pad + (1 - normalized) * innerHeight;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .filter(Boolean)
      .join(" ");

    return points
      ? `<polyline fill="none" stroke="${metric.color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" points="${points}" />`
      : "";
  });

  const grid = [0.25, 0.5, 0.75]
    .map((ratio) => `<line x1="${pad}" y1="${pad + innerHeight * ratio}" x2="${width - pad}" y2="${pad + innerHeight * ratio}" stroke="rgba(159,176,201,0.12)" />`)
    .join("");

  const labels = [
    `<text x="${pad}" y="18" fill="#9fb0c9" font-size="12">Trend lines are normalized to each metric range</text>`,
    ...metrics.map((metric, index) => `<text x="${pad + index * 170}" y="${height - 6}" fill="${metric.color}" font-size="12">${metric.label}</text>`),
  ].join("");

  trendChartEl.innerHTML = `
    <rect x="0" y="0" width="${width}" height="${height}" rx="18" fill="rgba(15,23,42,0.55)" />
    ${grid}
    ${lines.join("")}
    ${labels}
  `;
}

function formatStat(value, suffix) {
  return value == null ? "--" : `${Number(value).toFixed(1)} ${suffix}`;
}

function formatRange(min, max, suffix) {
  if (min == null || max == null) return "--";
  return `${Number(min).toFixed(1)} - ${Number(max).toFixed(1)} ${suffix}`;
}

function displayValue(value, suffix) {
  if (value == null) return "--";
  const numeric = Number(value);
  return `${Number.isInteger(numeric) ? numeric : numeric.toFixed(1)} ${suffix}`;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

async function handleLogout() {
  try {
    await fetch("/api/auth/logout", { method: "POST" });
  } catch (_err) {
    // Ignore logout network errors.
  }

  window.location.href = "/login";
}
