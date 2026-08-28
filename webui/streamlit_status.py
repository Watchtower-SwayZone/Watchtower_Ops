import streamlit as st
import subprocess, json, os, time

st.set_page_config(page_title="SwayZone Quick Triage", layout="wide")
st.title("SwayZone Quick Triage")

st.header("PM2 Processes")
try:
    out = subprocess.check_output(["pm2", "jlist"], universal_newlines=True)
    data = json.loads(out)
    rows = []
    for p in data:
        name = p.get("name") or p.get("pm2_env", {}).get("name", "")
        status = p.get("pm2_env", {}).get("status", "")
        restarts = p.get("pm2_env", {}).get("restart_time", 0)
        mem = p.get("monit", {}).get("memory", 0)
        cpu = p.get("monit", {}).get("cpu", 0)
        rows.append({"Process": name, "Status": status, "Restarts": restarts, "Memory": f"{mem} bytes", "CPU": f"{cpu}%"})
    st.table(rows)
except Exception as e:
    st.error(f"pm2 not available or failed: {e}")

st.header("Recent Watchtower Log (tail)")
log_path = os.path.join("logs", "Watchtower_Log.json")
if os.path.exists(log_path):
    with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()[-200:]
    st.code("".join(lines[-200:]))
else:
    st.info("No Watchtower_Log.json found in logs/")

st.header("Quick Actions")
if st.button("Restart chrome-mcp"):
    try:
        subprocess.check_output(["pm2", "restart", "chrome-mcp"])
        st.success("Restart command sent")
    except Exception as e:
        st.error(f"Failed to restart: {e}")