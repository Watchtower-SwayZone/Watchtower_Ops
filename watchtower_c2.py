import streamlit as st
import json
import asyncpg
import asyncio
import os
from pathlib import Path

st.set_page_config(page_title="WATCHTOWER C2 OPERATIONAL DASHBOARD", layout="wide", page_icon="🛡️")

st.title("🛡️ WATCHTOWER C2: PERSONAL INTELLIGENCE HUB")
st.caption("Environment: Host OptiPlex 3050 | Storage: D:\\Watchtower_Ops | Local Mode: Active")
st.markdown("---")

tab1, tab2 = st.tabs(["📁 Extracted Dossiers", "🗄️ PostgreSQL Vault"])

with tab1:
    dossier_dir = Path("D:/Watchtower_Ops/Dossiers")
    if dossier_dir.exists():
        files = list(dossier_dir.glob("*.json"))
        if files:
            selected_file = st.selectbox("Select Target Dossier:", [f.name for f in files])
            if selected_file:
                with open(dossier_dir / selected_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Target Handle", data.get("target", "N/A"))
                    st.subheader("Operational URLs")
                    for url in data.get("operational_urls", []):
                        st.code(url, language="text")
                with col2:
                    st.metric("Page Title", data.get("page_title", "N/A"))
                    st.subheader("Repositories")
                    for repo in data.get("repositories", []):
                        st.code(repo, language="text")
        else:
            st.warning("No JSON dossiers found in D:\\Watchtower_Ops\\Dossiers")
    else:
        st.error("Dossiers directory missing.")

with tab2:
    st.subheader("Vault Status (PostgreSQL)")
    if st.button("Query Database Records"):
        DB_USER = os.environ.get("DB_USER", "watchtower_admin")
        DB_PASS = os.environ.get("DB_PASS", "watchtower_secure_2026")
        DB_NAME = os.environ.get("DB_NAME", "watchtower_admin")
        
        async def fetch_records():
            try:
                conn = await asyncpg.connect(user=DB_USER, password=DB_PASS, database=DB_NAME, host="127.0.0.1")
                rows = await conn.fetch("SELECT target, platform, ingestion_status, LENGTH(artifact) as payload_bytes FROM recon_data")
                await conn.close()
                return [dict(r) for r in rows]
            except Exception as e:
                return str(e)

        records = asyncio.run(fetch_records())
        if isinstance(records, list):
            st.dataframe(records, use_container_width=True)
        else:
            st.error(f"Database Connection Error: {records}")
