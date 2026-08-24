import streamlit as st
import asyncio
import asyncpg
import aiohttp
import os
import psutil

st.set_page_config(page_title="Watchtower C2", layout="wide", page_icon="🛡️")

# --- SIDEBAR TELEMETRY ---
st.sidebar.title("⚙️ System Telemetry")
st.sidebar.metric(label="CPU Load (Host)", value=f"{psutil.cpu_percent(interval=0.1)}%")
st.sidebar.metric(label="RAM Usage (Host)", value=f"{psutil.virtual_memory().percent}%")
st.sidebar.markdown("---")
st.sidebar.header("🎯 Target Selection")
target = st.sidebar.text_input("Active Target", value="karenkaki")

st.title("🛡️ Watchtower Command Center")
st.markdown("---")

# --- DATABASE FUNCTION ---
async def fetch_ledger(target_name):
    db_user = os.environ.get("DB_USER", "watchtower_admin")
    db_pass = os.environ.get("DB_PASS", "watchtower_secure_2026")
    db_name = os.environ.get("DB_NAME", "watchtower_admin")
    try:
        conn = await asyncpg.connect(user=db_user, password=db_pass, database=db_name, host="127.0.0.1")
        records = await conn.fetch("SELECT platform, ingestion_status, length(artifact) as byte_size, artifact FROM recon_data WHERE target = $1 ORDER BY platform", target_name)
        await conn.close()
        return records
    except Exception as e:
        st.error(f"Database Connection Error: {e}")
        return []

# --- LOCAL INFERENCE FUNCTION ---
async def run_local_synthesis(records):
    raw_intel = ""
    for r in records:
        if r['ingestion_status'] == 'EXTRACTED' and r['artifact']:
            cleaned = r['artifact'][:2000]
            raw_intel += f"\n--- DATA FROM {r['platform'].upper()} ---\n{cleaned}\n"
    if not raw_intel:
        return "No extracted payload data available for synthesis."

    payload = {
        "model": "dolphin-mistral",
        "messages": [
            {"role": "system", "content": "You are a Watchtower Intelligence Analyst. You are reading a STATIC forensic document. DO NOT attempt to visit any URLs. Output strictly in bullet points under: [TECHNICAL SKILLS], [ALIASES], [LOCATIONS], [OPERATIONAL BEHAVIOR]."},
            {"role": "user", "content": f"Extract facts from this static text dump:\n\n<FORENSIC_DATA>\n{raw_intel}\n</FORENSIC_DATA>"}
        ],
        "stream": False,
        "options": {"temperature": 0.1, "num_ctx": 8192}
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post('http://127.0.0.1:11434/api/chat', json=payload) as response:
                if response.status == 200:
                    result = await response.json()
                    return result['message']['content']
                else:
                    return f"Ollama API Error: HTTP {response.status}"
    except Exception as err:
        return f"Failed to connect to local Ollama daemon: {err}"

# --- MAIN LAYOUT ---
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("📊 Vault Ledger (PostgreSQL)")
    records = asyncio.run(fetch_ledger(target))
    if records:
        data = [{"Platform": r['platform'], "Status": r['ingestion_status'], "Size (Bytes)": r['byte_size'] or 0} for r in records]
        st.dataframe(data, use_container_width=True)
    else:
        st.warning("No records found in database for this target.")

with col2:
    st.subheader("🧠 Local Intelligence Synthesis")
    if st.button("🚀 Execute Local Synthesis (Ollama)", use_container_width=True):
        if records:
            with st.spinner("Processing extracted payloads via dolphin-mistral (8K Context)..."):
                dossier_text = asyncio.run(run_local_synthesis(records))
                st.success("Synthesis Complete")
                st.text_area("Generated Intelligence Dossier", value=dossier_text, height=350)
        else:
            st.error("Cannot synthesize: Vault ledger is empty.")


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
