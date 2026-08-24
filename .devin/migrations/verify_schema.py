#!/usr/bin/env python3
"""Verify database schema after migration"""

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
    
    # Get all tables
    cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
    tables = [row[0] for row in cursor.fetchall()]
    print("Tables in database:", tables)
    
    # Check for any subject_id columns (should not exist)
    cursor.execute("""
        SELECT table_name, column_name 
        FROM information_schema.columns 
        WHERE column_name = 'subject_id'
    """)
    subject_id_cols = cursor.fetchall()
    if subject_id_cols:
        print("WARNING: Found subject_id columns:", subject_id_cols)
    else:
        print("No subject_id columns found (schema is consistent)")
    
    # Check for target columns
    cursor.execute("""
        SELECT table_name, column_name 
        FROM information_schema.columns 
        WHERE column_name = 'target'
    """)
    target_cols = cursor.fetchall()
    if target_cols:
        print("Target columns found:", target_cols)
    else:
        print("No target columns found (expected for fresh database)")
    
    cursor.close()
    conn.close()
    
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)