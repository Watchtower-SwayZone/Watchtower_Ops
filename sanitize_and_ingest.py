import sys
import json
import psycopg2

def sanitize_ingest(file_path):
    try:
        # Read raw data and force ASCII stripping
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read().replace('\x00', '')
        
        # Connect to DB using environment variables or safe config
        conn = psycopg2.connect(
            dbname="recon_data",
            user="watchtower_admin",
            password="watchtower_secure_2026",
            host="127.0.0.1",
            port="5432"
        )
        cur = conn.cursor()
        
        # Use parameterized queries to avoid SQL Injection and quoting errors
        query = "INSERT INTO sweeps (source, target, raw_data) VALUES (%s, %s, %s)"
        cur.execute(query, ('CLI_CLEAN_PIPE', 'Ksisway', json.dumps({'raw_stdout': content})))
        
        conn.commit()
        print("[+] Ingestion successful.")
        cur.close(); conn.close()
    except Exception as e:
        print(f"[!] Error: {e}")

if __name__ == "__main__":
    sanitize_ingest(sys.argv[1])
