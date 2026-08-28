const Exo = (() => {
  const EXO_BASE = "http://localhost:8082/exocortex";

  async function fetchJSON(url) {
    try { return await (await fetch(url)).json(); }
    catch { return null; }
  }

  async function updateTaskStream() {
    const data = await fetchJSON(\\/dashboard/tasks\);
    const el = document.getElementById("exo-tasks");
    if (!el) return;
    if (!data) return el.innerHTML = "<p>Exocortex offline</p>";

    el.innerHTML = data.map(t => 
      <div class="task">
        <strong></strong>
        <span class="status "></span>
        <span></span>
        <span></span>
        <button onclick="Exo.loadArtifacts('')">Artifacts</button>
      </div>
    ).join("");
  }

  async function updateAgents() {
    const data = await fetchJSON(\\/dashboard/agents\);
    const el = document.getElementById("exo-agent-cards");
    if (!el) return;
    if (!data) return el.innerHTML = "<p>No agent telemetry</p>";

    el.innerHTML = data.map(a => 
      <div class="agent-card ">
        <h3></h3>
        <p>Status: </p>
        <p>Tasks: </p>
        <p>Errors: </p>
        <p>Last heartbeat: </p>
      </div>
    ).join("");
  }

  async function loadArtifacts(taskId) {
    const data = await fetchJSON(\\/dashboard/tasks/\/artifacts\);
    const list = document.getElementById("exo-artifact-list");
    const preview = document.getElementById("exo-artifact-preview");
    if (!list || !preview) return;

    if (!data || !data.length) {
      list.innerHTML = "<p>No artifacts</p>";
      preview.textContent = "";
      return;
    }

    list.innerHTML = data.map(a => 
      <div class="artifact" onclick="Exo.previewArtifact('', '')">
        <strong></strong> — 
      </div>
    ).join("");
  }

  async function previewArtifact(taskId, artifactId) {
    const data = await fetchJSON(\\/tasks/\/artifacts/\\);
    const preview = document.getElementById("exo-artifact-preview");
    if (!preview) return;
    preview.textContent = JSON.stringify(data, null, 2);
  }

  async function updateControlSurface() {
    const state = await fetchJSON(\\/control/state\);
    const mode = document.getElementById("exo-mode");
    const toggles = document.getElementById("exo-agent-toggles");
    if (!mode || !toggles) return;

    if (!state) {
      mode.innerHTML = "<p>Control state unavailable</p>";
      toggles.innerHTML = "";
      return;
    }

    mode.innerHTML = \<p>Mode: <strong>\</strong></p>\;

    toggles.innerHTML = Object.entries(state.agents).map(([agent, status]) => 
      <button onclick="Exo.toggleAgent('', '')">
        : 
      </button>
    ).join("");
  }

  async function toggleAgent(agent, current) {
    const newState = current === "enabled" ? "disabled" : "enabled";
    await fetch(\\/control/state\, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({ agents: { [agent]: newState } })
    });
    updateControlSurface();
  }

  async function killSwitch() {
    await fetch(\\/control/kill\, { method: "POST" });
    updateControlSurface();
    updateTaskStream();
  }

  async function pingRouter() {
    const start = performance.now();
    let ok = false;
    try {
      const res = await fetch(\\/health\);
      ok = res.ok;
    } catch {}

    const latency = performance.now() - start;
    const h = document.getElementById("exo-health");
    const l = document.getElementById("exo-latency");
    if (!h || !l) return;

    h.textContent = \Health: \\;
    l.textContent = \Last ping: \ ms\;
  }

  function startPolling() {
    updateTaskStream();
    updateAgents();
    updateControlSurface();
    pingRouter();
    setInterval(() => {
      updateTaskStream();
      updateAgents();
      updateControlSurface();
      pingRouter();
    }, 2000);
  }

  return { startPolling, loadArtifacts, previewArtifact, toggleAgent, killSwitch };
})();

window.addEventListener("DOMContentLoaded", () => {
  const killBtn = document.getElementById("exo-kill");
  if (killBtn) killBtn.onclick = Exo.killSwitch;
  Exo.startPolling();
});
function exoBootSequence() {
  const boot = document.getElementById("exo-boot");
  if (!boot) return;
  setTimeout(() => { boot.children[1].textContent = "> BRIDGE ONLINE [OK]"; }, 800);
  setTimeout(() => { boot.children[2].textContent = "> COMPANION TO AI LIVING: ACTIVE"; }, 1600);
  setTimeout(() => { boot.classList.add("hidden"); }, 2600);
}
window.addEventListener("DOMContentLoaded", exoBootSequence);
async function updateCompanionPresence() {
  const el = document.getElementById("companion-indicator");
  if (!el) return;
  try {
    const res = await fetch("http://localhost:8082/exocortex/health");
    if (res.ok) {
      el.classList.remove("offline");
      el.querySelector("span").textContent = "Companion AI: ONLINE";
    } else {
      el.classList.add("offline");
      el.querySelector("span").textContent = "Companion AI: OFFLINE";
    }
  } catch {
    el.classList.add("offline");
    el.querySelector("span").textContent = "Companion AI: OFFLINE";
  }
}
setInterval(updateCompanionPresence, 3000);
window.addEventListener("DOMContentLoaded", updateCompanionPresence);
