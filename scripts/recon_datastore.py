import psycopg2
import json
import sys
import os
from pathlib import Path

# Add parent directory to path to import config
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import get_config, StartupError

# Load configuration
try:
    config = get_config()
except StartupError as e:
    print(f"[!] Configuration Error: {e}")
    print("[!] Please ensure your .env file is properly configured.")
    sys.exit(1)

# Natively routes to the Postgres container via the Docker bridge
DB_HOST = config.db_host

def get_db_connection():
    return psycopg2.connect(
        dbname=config.db_name,
        user=config.db_user,
        password=config.db_password,
        host=DB_HOST,
        port=config.db_port
    )

def log_sweep(target, source, raw_data_dict):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO sweeps (target, source, raw_data) VALUES (%s, %s, %s)",
        (target, source, json.dumps(raw_data_dict))
    )
    conn.commit()
    cursor.close()
    conn.close()
