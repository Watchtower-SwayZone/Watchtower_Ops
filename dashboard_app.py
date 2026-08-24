# [Environment: Python Virtual Environment]
import streamlit as st
import asyncio
import nest_asyncio
import threading
import queue
import time
import sys
import os
import re
import collections
import logging

# ENFORCE HEADLESS RENDERING: Matplotlib must run without a GUI backend
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Resolve loop conflicts within notebook-backed kernels
nest_asyncio.apply()

# Configure logging to write strictly to stderr to prevent stdout stream pollution
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [sz_dashboard] %(levelname)s: %(message)s",
    stream=sys.stderr
)
logger = logging.getLogger("SwayZoneDashboard")

# --- STATE MACHINE INITIALIZATION ---
if 'scan_state' not in st.session_state:
    st.session_state.scan_state = "IDLE"
if 'telemetry_records' not in st.session_state:
    st.session_state.telemetry_records = []
if 'data_queue' not in st.session_state:
    st.session_state.data_queue = queue.Queue()
if 'stop_event' not in st.session_state:
    st.session_state.stop_event = threading.Event()

# --- HELPER CLASSES: NLP ENGINE ---
class HeadlessNlpEngine:
    def __init__(self):
        self.standard_stops = set([
            "the", "a", "an", "and", "or", "but", "if", "then", "else", "to", "for", 
            "in", "on", "at", "by", "with", "from", "of", "is", "was", "were", "be", 
            "been", "this", "that", "these", "those", "it", "its", "i", "you", "he", 
            "she", "they", "them", "we", "us", "our", "their", "my", "your", "has", "have", "had"
        ])
        self.system_stops = set([
            "prompted", "feedback", "gave", "response", "sensitive", "unspecified",
            "assistant", "operator", "telemetry", "dispatch", "engine", "status", "action"
        ])

    def parse_log_payloads(self, log_path):
        cleaned_tokens = []
        if not os.path.exists(log_path):
            return []
        try:
            with open(log_path, "r", encoding="utf-8") as f:
                for line in f:
                    # Strip standard timestamps and metadata wrappers
                    clean_line = re.sub(r"\[.*?\]", "", line)
                    words = re.findall(r"\b[a-zA-Z]+\b", clean_line.lower())
                    for word in words:
                        if word in self.standard_stops or word in self.system_stops:
                            continue
                        cleaned_tokens.append(word)
            return cleaned_tokens
        except Exception as e:
            logger.error(f"NLP Parser error: {str(e)}")
            return []

# --- STREAMLIT UI CONFIGURATION ---
st.set_page_config(page_title="SwayZone Command Center", layout="wide")
st.title("🛡️ SwayZone Command Center")

tab11, tab12 = st.tabs(["🛰️ Tab 11: Decoupled OSINT Scanner", "📊 Tab 12: NLP Token Telemetry"])

# --- TAB 11: OSINT SCANNER ---
with tab11:
    st.subheader("Thread-Isolated Username Extraction Frame")
    
    target_user = st.text_input("Target Username:", placeholder="e.g. KsiSway", key="osint_target")
    
    if st.button("🚀 Ignite Telemetry Scan"):
        if not target_user:
            st.error("Error: Target username parameter required.")
        else:
            st.session_state.scan_state = "SCANNING"
            st.session_state.telemetry_records = []
            st.session_state.data_queue = queue.Queue()
            st.session_state.stop_event.clear()
            
            # Simulated async thread worker (mimicking Maigret library integration)
            def mock_scan_worker(user, q, stop_sig):
                mock_sites = ["GitHub", "Discord", "Keybase", "Twitter/X", "YouTube"]
                for site in mock_sites:
                    if stop_sig.is_set():
                        break
                    time.sleep(1.0)
                    q.put({"site": site, "url": f"https://{site.lower()}.com/{user}", "status": "HIT"})
                q.put({"status": "TERMINATE"})
                
            t = threading.Thread(target=mock_scan_worker, args=(target_user, st.session_state.data_queue, st.session_state.stop_event), daemon=True)
            t.start()
            st.rerun()
            
    # Process scan results queue
    if st.session_state.scan_state == "SCANNING":
        while True:
            try:
                msg = st.session_state.data_queue.get_nowait()
                if msg.get("status") == "TERMINATE":
                    st.session_state.scan_state = "COMPLETE"
                    st.rerun()
                else:
                    st.session_state.telemetry_records.append(msg)
            except queue.Empty:
                break
        time.sleep(0.35)
        st.rerun()

    # Render results
    for rec in st.session_state.telemetry_records:
        st.success(f"✔️ Account located on **{rec['site']}**: [Profile Ingress]({rec['url']})")

# --- TAB 12: NLP TOKEN TELEMETRY ---
with tab12:
    st.subheader("Structure-Aware Log Parser & Intensity Metrics")
    st.markdown("This control surface monitors `C2_Activity.log` to extract high-utility technical targets while filtering out system noise [6].")
    
    log_file_path = "D:\\SwayZone_Ops\\C2_Activity.log"
    
    # Render dry-run warning if the log doesn't exist yet
    if not os.path.exists(log_file_path):
        st.warning(f"Awaiting telemetry file generation. Staging path empty: `{log_file_path}`")
    else:
        nlp = HeadlessNlpEngine()
        tokens = nlp.parse_log_payloads(log_file_path)
        
        if not tokens:
            st.info("Log parsed successfully. No active target tokens identified.")
        else:
            # Aggregate token frequency counts
            counter = collections.Counter(tokens)
            top_tokens = counter.most_common(12)
            
            # Split dictionary keys and values for matplotlib processing
            labels, counts = zip(*top_tokens) if top_tokens else ([], [])
            
            col_metrics, col_plot = st.columns([7, 8])
            
            with col_metrics:
                st.metric("Total Extracted Tokens", len(tokens))
                st.metric("Unique Lexical Keys", len(counter.keys()))
                
                # Render clean structural tabular feedback
                st.markdown("**Core Lexical Distribution**")
                st.dataframe(
                    [{"Target Variable": k, "Occurrence Frequency": v} for k, v in top_tokens],
                    use_container_width=True
                )
                
            with col_plot:
                # Generate headless bar chart
                fig, ax = plt.subplots(figsize=(8, 5))
                # Dark slate dashboard aesthetic matching SwayZone theme
                fig.patch.set_facecolor('#0E1117')
                ax.set_facecolor('#0E1117')
                
                # Plot horizontal bar chart for readable labels
                bars = ax.barh(labels, counts, color='#4A90E2', edgecolor='#2B5B84')
                
                # Customize axes and labels for clear visibility
                ax.spines['top'].set_visible(False)
                ax.spines['right'].set_visible(False)
                ax.spines['left'].set_color('#888888')
                ax.spines['bottom'].set_color('#888888')
                ax.tick_params(colors='#888888', labelsize=10)
                ax.set_title("NLP Keyword Intensity Matrix", color='#FFFFFF', fontsize=14, pad=15)
                ax.set_xlabel("Instance Counts", color='#FFFFFF', labelpad=10)
                ax.invert_yaxis()  # Put highest counts at the top
                
                # Render chart output securely
                st.pyplot(fig)
                plt.close(fig) # Prevent Matplotlib object accumulator memory leak
