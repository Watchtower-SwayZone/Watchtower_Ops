-- Migration Script: Fix sweeps table schema conflict
-- Issue: Column naming inconsistency between 'subject_id' and 'target'
-- Solution: Standardize on 'target' column name
-- Date: 2026-08-24
-- Author: Security Remediation

BEGIN;

-- Check if column 'subject_id' exists and rename it to 'target'
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'sweeps' AND column_name = 'subject_id'
    ) THEN
        -- Rename subject_id to target if it exists
        ALTER TABLE sweeps RENAME COLUMN subject_id TO target;
        RAISE NOTICE 'Column subject_id renamed to target';
    ELSE
        RAISE NOTICE 'Column subject_id does not exist, no rename needed';
    END IF;
END $$;

-- Ensure target column exists and has correct constraints
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns 
        WHERE table_name = 'sweeps' AND column_name = 'target'
    ) THEN
        -- Add target column if it doesn't exist
        ALTER TABLE sweeps ADD COLUMN target TEXT NOT NULL DEFAULT '';
        RAISE NOTICE 'Column target added to sweeps table';
    ELSE
        RAISE NOTICE 'Column target already exists';
    END IF;
END $$;

-- Drop old index if it exists and create new standardized index
DROP INDEX IF EXISTS idx_sweeps_subject;
CREATE INDEX IF NOT EXISTS idx_sweeps_target ON sweeps(target);

-- Verify the schema
SELECT column_name, data_type, is_nullable 
FROM information_schema.columns 
WHERE table_name = 'sweeps' 
ORDER BY ordinal_position;

COMMIT;

-- Rollback procedure (if needed):
-- BEGIN;
-- ALTER TABLE sweeps RENAME COLUMN target TO subject_id;
-- DROP INDEX IF EXISTS idx_sweeps_target;
-- CREATE INDEX idx_sweeps_subject ON sweeps(subject_id);
-- COMMIT;