import psycopg2

try:
    conn = psycopg2.connect(
        dbname="recon_data",
        user="watchtower_admin",
        password="watchtower_secure_2026",
        host="127.0.0.1",
        port="5432"
    )
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS sweeps CASCADE;")
    cur.execute("""
        CREATE TABLE sweeps (
            id SERIAL PRIMARY KEY,
            subject_id TEXT NOT NULL,
            source TEXT NOT NULL,
            raw_data JSONB NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cur.execute("CREATE INDEX idx_sweeps_subject ON sweeps(subject_id);")
    conn.commit()
    print("[+] Migration successful: sweeps table updated.")
    cur.close()
    conn.close()
except Exception as e:
    print(f"[!] Migration failed: {e}")
