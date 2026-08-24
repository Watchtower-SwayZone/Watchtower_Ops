# [ENVIRONMENT: Host OS (OptiPlex) / Python Automation Patch]
# FILE: inject_hud.py

import os

target_file = "c2_dashboard.py"

exocortex_module = '''
# --- EXOCORTEX HUD AUTOMATED INJECTION ---
EXOCORTEX_HUD_HTML = """
<div id="exocortex-hud" style="background: #0d1117; color: #58a6ff; font-family: monospace; padding: 15px; border: 1px solid #30363d; border-radius: 6px; margin-top: 20px;">
    <h3>EXOCORTEX HUD MATRIX</h3>
    <div style="display: flex; justify-content: space-between; align-items: center; background: #161b22; padding: 10px; margin-bottom: 10px; border: 1px solid #30363d;">
        <div>
            <strong>Mode:</strong> <span id="exo-mode" style="color: #3fb950;">Loading...</span> | 
            <strong>Kill Switch:</strong> <span id="exo-kill" style="color: #f85149;">ARMED</span>
        </div>
        <button onclick="triggerKillSwitch()" style="background: #da3633; color: white; border: none; padding: 6px 12px; font-weight: bold; cursor: pointer;">🚨 GLOBAL KILL SWITCH</button>
    </div>
    <div style="background: #161b22; padding: 10px; border: 1px solid #30363d;">
        <h4>Active Task Stream</h4>
        <ul id="exo-task-list" style="list-style: none; padding: 0; margin: 0; font-size: 12px; max-height: 150px; overflow-y: auto;">
            <li style="color: #8b949e;">Awaiting task telemetry from local router...</li>
        </ul>
    </div>
</div>
<script>
const EXO_API = "http://127.0.0.1:8082/exocortex";
async function fetchExoState() {
    try {
        let res = await fetch(`${EXO_API}/control/state`);
        let data = await res.json();
        document.getElementById("exo-mode").innerText = data.mode.toUpperCase();
    } catch (e) {
        document.getElementById("exo-mode").innerText = "OFFLINE";
        document.getElementById("exo-mode").style.color = "#f85149";
    }
}
async function triggerKillSwitch() {
    if(confirm("CRITICAL: Engage Global Kill Switch? All agents will be disabled.")) {
        let res = await fetch(`${EXO_API}/control/kill`, { method: "POST" });
        if(res.ok) {
            alert("KILL SWITCH ENGAGED. Agents paused.");
            fetchExoState();
        }
    }
}
setInterval(fetchExoState, 5000);
fetchExoState();
</script>
"""
# --- END INJECTION ---
'''.strip()

if os.path.exists(target_file):
    with open(target_file, "a", encoding="utf-8") as f:
        f.write("\n\n" + exocortex_module + "\n")
    print(f"[+] Successfully injected Exocortex HUD module into {target_file}")
else:
    print(f"[-] Error: {target_file} not found in current directory.")