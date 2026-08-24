import psycopg2
import sys

try:
    conn = psycopg2.connect("postgresql://readonly_user:watchtower_readonly_2026@127.0.0.1:5432/recon_data")
    cur = conn.cursor()
    cur.execute("SELECT target FROM sweeps WHERE target='Ksisway' LIMIT 1")
    row = cur.fetchone()
    if row:
        print(row[0])
    cur.close()
    conn.close()
except Exception as e:
    print("Error:", e, file=sys.stderr)
    sys.exit(1)
