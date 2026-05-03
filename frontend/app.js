const usernameDisplay = document.getElementById("usernameDisplay");
const readingNumberEl = document.getElementById("readingNumber");
const statusEl = document.getElementById("status");
const serialEl = document.getElementById("serial");
const hrEl = document.getElementById("hr");
const spo2El = document.getElementById("spo2");
const tempEl = document.getElementById("temp");
const updatedEl = document.getElementById("updated");
const serialErrorEl = document.getElementById("serialError");
const onBtnEl = document.getElementById("onBtn");
const retakeBtnEl = document.getElementById("retakeBtn");
const offBtnEl = document.getElementById("offBtn");
const saveBtnEl = document.getElementById("saveBtn");
const saveResultEl = document.getElementById("saveResult");
const logoutBtn = document.getElementById("logoutBtn");

let currentUser = null;
let lastStableHR = null;
let lastStableSPO2 = null;
let lastStableTempC = null;
let readingsSaved = 0;
let pollInterval = null;

checkCurrentUser();
logoutBtn.addEventListener("click", handleLogout);
onBtnEl.addEventListener("click", () => sendCommand("SENSOR_ON"));
retakeBtnEl.addEventListener("click", () => sendCommand("RETAKE"));
offBtnEl.addEventListener("click", () => sendCommand("SENSOR_OFF"));
saveBtnEl.addEventListener("click", saveReading);

async function checkCurrentUser() {
  try {
    const response = await fetch("/api/auth/current");
    const data = await response.json();
    if (!data.logged_in) {
      window.location.href = "/login";
      return;
    }

    currentUser = { username: data.username, user_id: data.user_id };
    usernameDisplay.textContent = currentUser.username;
    readingsSaved = data.readings_count || 0;
    readingNumberEl.textContent = readingsSaved;
    startPolling();
  } catch (_err) {
    window.location.href = "/login";
  }
}

function setStatus(text, level) {
  statusEl.textContent = text;
  statusEl.classList.remove("status-ok", "status-warn", "status-bad");
  statusEl.classList.add(level);
}

function clearLiveMetrics(value = "--") {
  hrEl.textContent = value;
  spo2El.textContent = value;
  tempEl.textContent = value;
}

function renderVitals(data) {
  serialEl.textContent = data.serial_connected ? `${data.port} connected` : "Disconnected";

  if (!data.serial_connected) {
    setStatus("Serial disconnected", "status-bad");
    clearLiveMetrics("--");
    saveBtnEl.disabled = true;
  } else if (data.status === "off") {
    setStatus("Measurement OFF", "status-warn");
    clearLiveMetrics("--");
    saveBtnEl.disabled = true;
  } else if (data.status === "waiting_for_finger") {
    setStatus("Place finger", "status-warn");
    clearLiveMetrics("--");
    saveBtnEl.disabled = true;
  } else if (data.status === "calculating") {
    setStatus("Calculating", "status-warn");
    clearLiveMetrics("...");
    saveBtnEl.disabled = true;
  } else if (data.status === "stable") {
    setStatus("Stable", "status-ok");
    hrEl.textContent = data.heart_rate ?? "--";
    spo2El.textContent = data.spo2 ?? "--";
    tempEl.textContent = data.temperature_c != null ? Number(data.temperature_c).toFixed(1) : "--";
    lastStableHR = data.heart_rate;
    lastStableSPO2 = data.spo2;
    lastStableTempC = data.temperature_c;
    saveBtnEl.disabled = false;
  } else {
    setStatus("Unstable", "status-warn");
    clearLiveMetrics("--");
    saveBtnEl.disabled = true;
  }

  updatedEl.textContent = data.updated_at || "-";
  serialErrorEl.textContent = data.error || "-";
}

async function poll() {
  try {
    const response = await fetch("/api/vitals", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    liveVitals = data;
    renderVitals(data);
  } catch (err) {
    setStatus("Backend not reachable", "status-bad");
    serialEl.textContent = "-";
    clearLiveMetrics("--");
    updatedEl.textContent = "-";
    serialErrorEl.textContent = String(err);
    saveBtnEl.disabled = true;
  }
}

async function sendCommand(message) {
  onBtnEl.disabled = true;
  retakeBtnEl.disabled = true;
  offBtnEl.disabled = true;

  if (message === "RETAKE") {
    setStatus("Calculating", "status-warn");
    clearLiveMetrics("...");
  }

  try {
    const response = await fetch("/api/serial/write", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message })
    });
    const payload = await response.json();
    if (!response.ok || !payload.ok) {
      throw new Error(payload.error || `HTTP ${response.status}`);
    }
  } catch (err) {
    saveResultEl.textContent = `Failed: ${String(err)}`;
  } finally {
    onBtnEl.disabled = false;
    retakeBtnEl.disabled = false;
    offBtnEl.disabled = false;
  }
}

async function saveReading() {
  if (!lastStableHR || !lastStableSPO2) {
    saveResultEl.textContent = "No stable reading to save";
    return;
  }

  saveBtnEl.disabled = true;
  saveResultEl.textContent = "Saving...";

  try {
    const response = await fetch("/api/reading/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        heart_rate: lastStableHR,
        spo2: lastStableSPO2,
        temperature_c: lastStableTempC
      })
    });

    const data = await response.json();
    if (!data.ok) throw new Error(data.error);
    saveResultEl.textContent = `Reading #${readingsSaved} saved`;
    setTimeout(() => {
      saveResultEl.textContent = "-";
    }, 2000);
  } catch (err) {
    saveResultEl.textContent = `Failed: ${String(err)}`;
  } finally {
    saveBtnEl.disabled = false;
  }
}

async function handleLogout() {
  try {
    await fetch("/api/auth/logout", { method: "POST" });
  } catch (_err) {
    // Ignore logout network errors.
  }

  stopPolling();
  window.location.href = "/login";
}

function startPolling() {
  stopPolling();
  poll();
  pollInterval = setInterval(poll, 1000);
}

function stopPolling() {
  if (pollInterval) {
    clearInterval(pollInterval);
    pollInterval = null;
  }
}
