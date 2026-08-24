BEGIN;
    CREATE TABLE IF NOT EXISTS sweeps (
        id SERIAL PRIMARY KEY,
        source TEXT NOT NULL,
        target TEXT NOT NULL,
        raw_data JSONB NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    CREATE INDEX IF NOT EXISTS idx_sweeps_target ON sweeps(target);
COMMIT;
