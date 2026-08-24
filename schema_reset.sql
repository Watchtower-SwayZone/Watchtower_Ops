BEGIN;
    -- Clean the contaminated state without relying on shell quoting
    DELETE FROM sweeps WHERE id = 15;
    TRUNCATE TABLE recon_ledger;
    
    -- Ensure schema structure exists
    CREATE TABLE IF NOT EXISTS sweeps (
        id SERIAL PRIMARY KEY,
        source TEXT,
        target TEXT,
        raw_data JSONB,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
COMMIT;
