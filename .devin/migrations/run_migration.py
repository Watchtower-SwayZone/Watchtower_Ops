#!/usr/bin/env python3
"""
Database Migration Runner
Executes schema migration using Python instead of psql command-line tool
Requires: pip install psycopg2-binary
"""

import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    import psycopg2
    from psycopg2 import sql
except ImportError:
    print("Error: psycopg2 not installed. Run: pip install psycopg2-binary")
    sys.exit(1)

def load_env():
    """Load environment variables from .env file"""
    env_file = project_root / ".env"
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()

def get_db_connection():
    """Get database connection from environment variables"""
    load_env()
    
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'recon_data'),
        user=os.getenv('POSTGRES_USER', 'watchtower_admin'),
        password=os.getenv('POSTGRES_PASSWORD', '')
    )

def execute_migration():
    """Execute the schema migration"""
    migration_file = Path(__file__).parent / 'fix_schema_conflict.sql'
    
    if not migration_file.exists():
        print(f"Error: Migration file not found: {migration_file}")
        sys.exit(1)
    
    with open(migration_file) as f:
        migration_sql = f.read()
    
    try:
        conn = get_db_connection()
        conn.autocommit = False
        cursor = conn.cursor()
        
        print("Executing migration...")
        cursor.execute(migration_sql)
        conn.commit()
        
        print("Migration completed successfully!")
        
        # Show verification results
        print("\nVerifying changes:")
        cursor.execute("""
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE column_name = 'target'
            ORDER BY table_name
        """)
        
        results = cursor.fetchall()
        if results:
            for table, column, dtype in results:
                print(f"  - {table}.{column} ({dtype})")
        else:
            print("  No 'target' columns found (may not exist in schema)")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Migration failed: {e}")
        if 'conn' in locals():
            conn.rollback()
            conn.close()
        sys.exit(1)

if __name__ == "__main__":
    print("Database Migration Runner")
    print("=" * 40)
    execute_migration()