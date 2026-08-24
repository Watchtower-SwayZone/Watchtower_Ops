-- Database Schema Rollback: Revert target to subject_id
-- This script reverses the schema standardization migration
-- Created: 2026-08-24
-- Description: Renames target column back to subject_id (rollback only)

BEGIN TRANSACTION;

-- Revert target to subject_id in telemetry table
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_name = 'telemetry' 
        AND column_name = 'target'
    ) THEN
        ALTER TABLE telemetry RENAME COLUMN target TO subject_id;
        RAISE NOTICE 'Column target renamed back to subject_id in telemetry table';
    ELSE
        RAISE NOTICE 'Column target does not exist in telemetry table - skipping';
    END IF;
END $$;

-- Revert target to subject_id in network_events table
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_name = 'network_events' 
        AND column_name = 'target'
    ) THEN
        ALTER TABLE network_events RENAME COLUMN target TO subject_id;
        RAISE NOTICE 'Column target renamed back to subject_id in network_events table';
    END IF;
END $$;

-- Revert target to subject_id in system_logs table
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_name = 'system_logs' 
        AND column_name = 'target'
    ) THEN
        ALTER TABLE system_logs RENAME COLUMN target TO subject_id;
        RAISE NOTICE 'Column target renamed back to subject_id in system_logs table';
    END IF;
END $$;

-- Verify the rollback
SELECT 
    table_name,
    column_name,
    data_type
FROM information_schema.columns
WHERE column_name = 'subject_id'
ORDER BY table_name;

COMMIT;