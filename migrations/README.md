# Database Migrations

This directory contains SQL migration scripts for database schema changes.

## Migration Scripts

### 001_fix_sweeps_schema.sql
**Purpose:** Fix column naming inconsistency in sweeps table  
**Issue:** Column naming conflict between 'subject_id' and 'target'  
**Solution:** Standardize on 'target' column name across all applications  
**Date:** 2026-08-24

**Changes:**
- Renames 'subject_id' column to 'target' if it exists
- Ensures 'target' column exists with proper constraints
- Updates index from idx_sweeps_subject to idx_sweeps_target
- Provides verification query to check final schema

**Usage:**
```bash
psql -h localhost -U watchtower_admin -d recon_data -f migrations/001_fix_sweeps_schema.sql
```

**Rollback:**
```sql
BEGIN;
ALTER TABLE sweeps RENAME COLUMN target TO subject_id;
DROP INDEX IF EXISTS idx_sweeps_target;
CREATE INDEX idx_sweeps_subject ON sweeps(subject_id);
COMMIT;
```

## Migration Procedure

1. **Backup Database:**
   ```bash
   pg_dump -h localhost -U watchtower_admin recon_data > backup_$(date +%Y%m%d_%H%M%S).sql
   ```

2. **Test Migration:**
   - Run migration on development/staging environment first
   - Verify application functionality with new schema

3. **Production Migration:**
   - Schedule maintenance window
   - Run backup immediately before migration
   - Execute migration script
   - Verify application functionality
   - Monitor for errors

4. **Post-Migration Verification:**
   - Check that all INSERT/SELECT operations work correctly
   - Verify application logs for any schema-related errors
   - Test all database-dependent features

## Safety Notes

- Always backup before running migrations
- Test in non-production environment first
- Have rollback procedure ready
- Monitor application behavior post-migration