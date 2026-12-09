async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || `Request failed: ${res.status}`);
  }
  return res.json();
}

async function loadScenarios() {
  const scenarios = await api("/api/scenarios");
  const select = document.getElementById("scenarioSelect");
  select.innerHTML = "";
  for (const [id, info] of Object.entries(scenarios)) {
    const opt = document.createElement("option");
    opt.value = id;
    opt.textContent = info.name;
    select.appendChild(opt);
  }
}

function renderSummary(summary) {
  document.getElementById("kpiFrames").textContent = summary.total_frames;
  document.getElementById("kpiAlerts").textContent = summary.total_alerts;
  document.getElementById("kpiCritical").textContent = summary.high_or_critical_alerts;
  document.getElementById("kpiEntities").textContent = summary.recurring_entities.length;
  document.getElementById("scenarioBadge").textContent = summary.scenario_id;
  document.getElementById("oneSentenceSummary").textContent = summary.one_sentence_summary;

  const recsList = document.getElementById("recommendationsList");
  recsList.innerHTML = "";
  for (const rec of summary.recommendations) {
    const li = document.createElement("li");
    li.textContent = rec;
    recsList.appendChild(li);
  }

  const entContainer = document.getElementById("entitiesList");
  entContainer.innerHTML = "";
  if (!summary.recurring_entities.length) {
    entContainer.innerHTML = `<p class="muted">No entities tracked yet.</p>`;
    return;
  }
  for (const ent of summary.recurring_entities) {
    const row = document.createElement("div");
    row.className = "entity-row";
    row.innerHTML = `
      <div>
        <strong>${ent.canonical_name}</strong>
        <div class="muted">${ent.zones.map(z => z.replaceAll("_", " ")).join(", ")} &bull; ${ent.first_seen}–${ent.last_seen}</div>
      </div>
      <span class="badge">${ent.sightings}x</span>
    `;
    entContainer.appendChild(row);
  }
}

function renderFrames(frames) {
  const container = document.getElementById("framesList");
  document.getElementById("frameCountLabel").textContent = `${frames.length} frame(s)`;
  container.innerHTML = "";

  if (!frames.length) {
    container.innerHTML = `<p class="muted">No frames match the current filter.</p>`;
    return;
  }

  for (const f of frames) {
    const card = document.createElement("div");
    card.className = `frame-card ${f.alerts.length ? "has-alert" : ""}`;
    const objTags = f.objects
      .map(o => `<span class="tag">${o.canonical_name}</span>`)
      .join("");
    const telem = f.telemetry;
    card.innerHTML = `
      <div class="frame-top">
        <span><strong>Frame #${f.frame_id}</strong> &bull; ${f.timestamp} &bull; ${f.location.replaceAll("_", " ")}</span>
        <span>${f.camera_mode} &bull; Alt ${telem.altitude_m}m &bull; Batt ${telem.battery_pct}%</span>
      </div>
      <div class="frame-log">${f.summary_log}</div>
      <div class="frame-raw">${f.raw_description}</div>
      <div class="tag-row">
        <span class="tag">Activity: ${f.activity}</span>
        ${objTags}
      </div>
    `;
    container.appendChild(card);
  }
}

function renderAlerts(alerts) {
  const container = document.getElementById("alertsList");
  container.innerHTML = "";
  if (!alerts.length) {
    container.innerHTML = `<p class="muted">No alerts raised in this patrol.</p>`;
    return;
  }
  for (const a of alerts) {
    const card = document.createElement("div");
    card.className = `alert-card sev-${a.severity}`;
    card.innerHTML = `
      <div class="alert-title">
        <span>${a.title}</span>
        <span>${a.severity.toUpperCase()}</span>
      </div>
      <div class="alert-msg">${a.message}</div>
      <div class="alert-rec">Action: ${a.recommendation}</div>
    `;
    container.appendChild(card);
  }
}

async function refreshAll() {
  const [summary, frames, alerts] = await Promise.all([
    api("/api/summary"),
    api("/api/frames"),
    api("/api/alerts"),
  ]);
  renderSummary(summary);
  renderFrames(frames);
  renderAlerts(alerts);
}

async function runQuery(e) {
  if (e) e.preventDefault();
  const params = new URLSearchParams();
  const q = document.getElementById("searchQuery").value.trim();
  const loc = document.getElementById("filterLocation").value.trim();
  const start = document.getElementById("filterStart").value.trim();
  const end = document.getElementById("filterEnd").value.trim();
  const alertsOnly = document.getElementById("filterAlertsOnly").checked;

  if (q) params.set("q", q);
  if (loc) params.set("location", loc);
  if (start) params.set("start_time", start);
  if (end) params.set("end_time", end);
  if (alertsOnly) params.set("only_alerts", "true");

  const frames = await api(`/api/frames?${params.toString()}`);
  renderFrames(frames);
}

async function askQuestion(question) {
  const box = document.getElementById("qaAnswerBox");
  box.classList.remove("hidden");
  box.textContent = "Analyzing indexed frames...";
  const res = await api("/api/ask", {
    method: "POST",
    body: JSON.stringify({ question }),
  });
  const refs = res.supporting_frames.length
    ? ` (Frames: ${res.supporting_frames.map(id => "#" + id).join(", ")})`
    : "";
  box.innerHTML = `<strong>Answer:</strong> ${res.answer}<div class="muted" style="margin-top:4px;">Mode: ${res.mode}${refs}</div>`;
}

document.addEventListener("DOMContentLoaded", async () => {
  await loadScenarios();
  await refreshAll();

  document.getElementById("runScenarioBtn").addEventListener("click", async () => {
    const scenario_id = document.getElementById("scenarioSelect").value;
    await api("/api/scenarios/run", {
      method: "POST",
      body: JSON.stringify({ scenario_id }),
    });
    document.getElementById("qaAnswerBox").classList.add("hidden");
    await refreshAll();
  });

  document.getElementById("searchForm").addEventListener("submit", runQuery);
  document.getElementById("resetQueryBtn").addEventListener("click", async () => {
    document.getElementById("searchForm").reset();
    await refreshAll();
  });

  document.getElementById("qaForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = document.getElementById("qaInput");
    if (!input.value.trim()) return;
    await askQuestion(input.value.trim());
  });

  document.querySelectorAll(".chip").forEach(btn => {
    btn.addEventListener("click", async () => {
      const q = btn.getAttribute("data-q");
      document.getElementById("qaInput").value = q;
      await askQuestion(q);
    });
  });

  document.getElementById("injectForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      frame_id: 999,
      description: document.getElementById("injDesc").value.trim(),
      camera_mode: "Thermal",
      telemetry: {
        timestamp: document.getElementById("injTime").value.trim(),
        location: document.getElementById("injLoc").value.trim(),
        battery_pct: Number(document.getElementById("injBatt").value),
        altitude_m: 15.0,
      },
    };
    await api("/api/frames/append", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    document.getElementById("injDesc").value = "";
    await refreshAll();
  });
});
