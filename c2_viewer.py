import streamlit as st
import json
from pathlib import Path

st.set_page_config(page_title="Watchtower OSINT Vault", layout="wide", page_icon="🛡️")

st.title("🛡️ Watchtower Intelligence Vault")
st.markdown("---")

dossier_dir = Path("D:/Watchtower_Ops/Dossiers")

if not dossier_dir.exists():
    st.error("[-] Dossier directory not found.")
    st.stop()

files = list(dossier_dir.glob("*.json"))
if not files:
    st.warning("[-] No extracted dossiers found in vault.")
    st.stop()

st.sidebar.header("Target Selection")
selected_file = st.sidebar.selectbox("Active Profiles:", [f.name for f in files])

if selected_file:
    with open(dossier_dir / selected_file, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    st.header(f"Target Identity: {data.get('target', 'UNKNOWN')}")
    st.subheader(f"Profile: {data.get('page_title', 'No Title')}")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🔗 Operational URLs")
        for url in data.get("operational_urls", []):
            st.code(url, language="text")
            
    with col2:
        st.markdown("### 📦 Associated Repositories")
        for repo in data.get("repositories", []):
            st.code(repo, language="text")
