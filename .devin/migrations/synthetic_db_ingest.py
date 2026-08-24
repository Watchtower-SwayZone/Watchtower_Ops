#!/usr/bin/env python3
"""
Synthetic Database Ingestion Test
Inserts test data into the PostgreSQL database to verify schema functionality
"""

import os
import sys
import random
from datetime import datetime, timedelta
from pathlib import Path
import psycopg2
from dotenv import load_dotenv

# Load environment variables
project_root = Path(__file__).parent.parent.parent
env_file = project_root / ".env"
if env_file.exists():
    load_dotenv(env_file)

def generate_synthetic_visual_telemetry(count=10):
    """Generate synthetic visual telemetry records"""
    source_ips = ["192.168.68.109", "192.168.68.112", "10.0.0.15"]
    target_labels = ["suspicious_activity", "anomaly_detected", "normal_traffic", "potential_threat"]
    
    records = []
    for _ in range(count):
        record = {
            'source_ip': random.choice(source_ips),
            'target_label': random.choice(target_labels),
            'confidence_score': round(random.uniform(0.500, 0.999), 3),
            'bbox_coords': [random.randint(0, 100) for _ in range(4)],
            'file_path': f"/synthetic/images/test_{random.randint(1000, 9999)}.jpg",
            'processed': random.choice([True, False])
        }
        records.append(record)
    return records

def generate_synthetic_mesh_sweeps(count=5):
    """Generate synthetic mesh sweep records"""
    records = []
    for _ in range(count):
        record = {
            'node_ip': f"192.168.68.{random.randint(1, 254)}",
            'mac_address': f"{random.randint(0, 255):02x}:{random.randint(0, 255):02x}:{random.randint(0, 255):02x}:{random.randint(0, 255):02x}:{random.randint(0, 255):02x}:{random.randint(0, 255):02x}",
            'status': random.choice(['active', 'inactive', 'suspicious', 'unknown']),
            'onto_serialized_data': f"synthetic_telemetry_payload_{random.randint(1000, 9999)}"
        }
        records.append(record)
    return records

def insert_synthetic_data():
    """Insert synthetic data into database"""
    try:
        conn = psycopg2.connect(
            host=os.getenv('POSTGRES_HOST', '127.0.0.1'),
            port=os.getenv('POSTGRES_PORT', '5432'),
            database=os.getenv('POSTGRES_DB', 'recon_data'),
            user=os.getenv('POSTGRES_USER', 'watchtower_admin'),
            password=os.getenv('POSTGRES_PASSWORD', '')
        )
        cursor = conn.cursor()
        
        # Insert visual telemetry
        visual_records = generate_synthetic_visual_telemetry(10)
        for record in visual_records:
            cursor.execute("""
                INSERT INTO visual_telemetry 
                (source_ip, target_label, confidence_score, bbox_coords, file_path, processed)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                record['source_ip'],
                record['target_label'],
                record['confidence_score'],
                record['bbox_coords'],
                record['file_path'],
                record['processed']
            ))
        
        # Insert mesh sweeps
        mesh_records = generate_synthetic_mesh_sweeps(5)
        for record in mesh_records:
            cursor.execute("""
                INSERT INTO mesh_sweeps 
                (node_ip, mac_address, status, onto_serialized_data)
                VALUES (%s, %s, %s, %s)
            """, (
                record['node_ip'],
                record['mac_address'],
                record['status'],
                record['onto_serialized_data']
            ))
        
        conn.commit()
        print(f"Successfully inserted {len(visual_records)} visual telemetry records")
        print(f"Successfully inserted {len(mesh_records)} mesh sweep records")
        
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"Error inserting synthetic data: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        return False

if __name__ == "__main__":
    print("Synthetic Database Ingestion Test")
    print("=" * 40)
    
    if insert_synthetic_data():
        print("Synthetic data insertion completed successfully")
    else:
        print("Synthetic data insertion failed")
        sys.exit(1)