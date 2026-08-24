#!/usr/bin/env python3
"""Verify synthetic data was inserted successfully"""

import os
import sys
from pathlib import Path
import psycopg2
from dotenv import load_dotenv

# Load environment variables
project_root = Path(__file__).parent.parent.parent
env_file = project_root / ".env"
if env_file.exists():
    load_dotenv(env_file)

try:
    conn = psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', '127.0.0.1'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'recon_data'),
        user=os.getenv('POSTGRES_USER', 'watchtower_admin'),
        password=os.getenv('POSTGRES_PASSWORD', '')
    )
    cursor = conn.cursor()
    
    # Check visual_telemetry data
    cursor.execute("SELECT COUNT(*) FROM visual_telemetry")
    visual_count = cursor.fetchone()[0]
    print(f"Visual telemetry records: {visual_count}")
    
    if visual_count > 0:
        cursor.execute("SELECT * FROM visual_telemetry LIMIT 3")
        sample_data = cursor.fetchall()
        print("Sample visual telemetry data:")
        for row in sample_data:
            print(f"  {row}")
    
    # Check mesh_sweeps data
    cursor.execute("SELECT COUNT(*) FROM mesh_sweeps")
    mesh_count = cursor.fetchone()[0]
    print(f"Mesh sweeps records: {mesh_count}")
    
    if mesh_count > 0:
        cursor.execute("SELECT * FROM mesh_sweeps LIMIT 3")
        sample_data = cursor.fetchall()
        print("Sample mesh sweeps data:")
        for row in sample_data:
            print(f"  {row}")
    
    cursor.close()
    conn.close()
    
    if visual_count > 0 or mesh_count > 0:
        print("Database contains synthetic test data")
    else:
        print("Database is empty - synthetic ingestion may have failed")
    
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)