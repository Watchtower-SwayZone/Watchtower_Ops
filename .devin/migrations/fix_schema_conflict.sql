-- Database Schema Migration: Fix subject_id vs target naming conflict
-- This script standardizes column naming to use 'target' consistently
-- Created: 2026-08-24
-- Description: Renames subject_id column to target for consistency across all applications

BEGIN TRANSACTION;

-- Check if subject_id column exists in telemetry table
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_name = 'telemetry' 
        AND column_name = 'subject_id'
    ) THEN
        -- Rename subject_id to target
        ALTER TABLE telemetry RENAME COLUMN subject_id TO target;
        RAISE NOTICE 'Column subject_id renamed to target in telemetry table';
    ELSE
        RAISE NOTICE 'Column subject_id does not exist in telemetry table - skipping';
    END IF;
END $$;

-- Check if subject_id column exists in other tables (add as needed)
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_name = 'network_events' 
        AND column_name = 'subject_id'
    ) THEN
        ALTER TABLE network_events RENAME COLUMN subject_id TO target;
        RAISE NOTICE 'Column subject_id renamed to target in network_events table';
    END IF;
END $$;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_name = 'system_logs' 
        AND column_name = 'subject_id'
    ) THEN
        ALTER TABLE system_logs RENAME COLUMN subject_id TO target;
        RAISE NOTICE 'Column subject_id renamed to target in system_logs table';
    END IF;
END $$;

-- Verify the changes
SELECT 
    table_name,
    column_name,
    data_type
FROM information_schema.columns
WHERE column_name = 'target'
ORDER BY table_name;

COMMIT;

-- ROLLBACK INSTRUCTIONS:
-- If you need to rollback this migration, run:
-- psql -h localhost -U watchtower_admin -d recon_data -f .devin/migrations/fix_schema_conflict_rollback.sql