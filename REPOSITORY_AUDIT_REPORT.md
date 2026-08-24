# SwayZone Ops Repository Audit Report

**Date:** 2026-08-24  
**Audit Type:** Security, Code Quality, and Architecture  
**Scope:** Full repository analysis excluding virtual environments

---

## 🔴 CRITICAL SECURITY ISSUES

### 1. Plain-Text Secrets Found

**HIGH PRIORITY:** Multiple files contain hardcoded credentials that should be moved to environment variables:

#### Application Code (Immediate Action Required):

1. **sz_auto_pair.py** (Line 20)
   - `VERIFIED_TOKEN = "60283082"`
   - **Risk:** Hardcoded authentication token
   - **Recommendation:** Move to environment variable `VERIFIED_TOKEN`

2. **apply_migration.py** (Line 7)
   - `password="watchtower_secure_2026"`
   - **Risk:** Database password in plain text
   - **Recommendation:** Use environment variable `POSTGRES_PASSWORD`

3. **sanitize_and_ingest.py** (Line 15)
   - `password="watchtower_secure_2026"`
   - **Risk:** Database password in plain text
   - **Recommendation:** Use environment variable `POSTGRES_PASSWORD`

4. **watchtower_mcp_cli.py** (Line 6)
   - `TOKEN = "fRYntVbAbCbVWEZN_jDjC"`
   - **Risk:** Hardcoded authentication token
   - **Recommendation:** Move to environment variable `MCP_TOKEN`

#### Dashboard Prototype (Secondary Priority):

5. **dashboard-prototype/scripts/recon_datastore.py** (Line 12)
   - `password="watchtower_secure_2026"`
   - **Risk:** Database password in plain text
   - **Recommendation:** Use environment variable

6. **dashboard-prototype/scripts/interrogate_monitor.py** (Line 6)
   - `TOKEN = "54873798"`
   - **Risk:** Hardcoded authentication token
   - **Recommendation:** Move to environment variable

7. **dashboard-prototype/deep-osint-expert/scripts/shodan_uplink_footprint.py** (Line 4)
   - `API_KEY = "IQWdvDATOYcnalSbosooLclRaIq7dk7g"`
   - **Risk:** Shodan API key exposed
   - **Recommendation:** Move to environment variable `SHODAN_API_KEY`

8. **dashboard-prototype/deep-osint-expert/scripts/shodan_ip_query.py** (Line 4)
   - `API_KEY = "IQWdvDATOYcnalSbosooLclRaIq7dk7g"`
   - **Risk:** Shodan API key exposed (duplicate)
   - **Recommendation:** Move to environment variable `SHODAN_API_KEY`

#### Archive Files (Low Priority - Historical):

9. **Takeout/** (Multiple files in archive)
   - Various hardcoded tokens and credentials
   - **Risk:** Historical data exposure
   - **Recommendation:** Archive cleanup, not immediate action

**Note:** Third-party library files (`.venv_v4`, `.venv`) contain test credentials that are acceptable for development.

---

## 🟡 CODE QUALITY ISSUES

### 2. Import Analysis Results

**Files Analyzed:** 7 main Python files  
**Result:** ✅ **EXCELLENT** - No unused imports found

**Files Audited:**
- `c2_dashboard.py` - All imports used, minor code duplication issue
- `c2_viewer.py` - All imports used
- `cli_c2.py` - All imports used
- `watchtower_c2.py` - All imports used
- `watchtower_c2_api_backend.py` - All imports used
- `extract_gui.py` - All imports used
- `dashboard.py` - All imports used

**Additional Code Quality Issue:**
- **c2_dashboard.py** (Lines 89-132 and 135-177): Duplicate `EXOCORTEX_HUD_HTML` blocks
  - **Impact:** Code redundancy, maintenance burden
  - **Recommendation:** Remove lines 135-177

---

## 🟠 ARCHITECTURE ISSUES

### 3. Model Definition Conflicts

**Status:** ✅ **ANALYSIS COMPLETE** - 5 significant conflicts found

#### CRITICAL: TelemetryPayload Model Conflict
- **Files:** `watchtower_c2_api_backend.py` vs `Takeout/.../c2_api.py.py`
- **Issue:** Different field definitions (timestamp/event vs target/details)
- **Impact:** API endpoint validation failures
- **Priority:** HIGH

#### CRITICAL: Database Schema Column Naming Conflict
- **Files:** `apply_migration.py` vs `scripts/recon_datastore.py` vs `sanitize_and_ingest.py`
- **Issue:** `subject_id` vs `target` column naming inconsistency
- **Impact:** INSERT/SELECT statement failures
- **Priority:** CRITICAL

#### HIGH: TypeScript Interface Naming Conflict
- **Files:** `types.ts` vs `watchtower_react_gui/src/types.ts`
- **Issue:** `SwayZoneStats` vs `WatchtowerStats` (identical fields, different names)
- **Impact:** Type compatibility issues
- **Priority:** MEDIUM

#### MEDIUM: Dossier JSON Schema Inconsistency
- **Files:** `cli_c2.py` vs `batch_extract.py` vs `extract_cli.py`
- **Issue:** Field name mismatches (`aliases_found` vs `aliases`)
- **Impact:** Incompatible dossier formats
- **Priority:** MEDIUM

#### LOW: IP Address Validation Method Conflict
- **Files:** Production vs prototype API backends
- **Issue:** Proper subnet validation vs insecure string matching
- **Impact:** Security vulnerability in prototypes
- **Priority:** LOW

**Models with No Conflicts:**
- `TargetPayload` - Consistent across 4 files
- `NmapPayload` - Consistent across 2 files
- `Exocortex schemas` - Centralized and consistent

---

## 🔵 CODE COMMENTS AND DEBT

### 4. TODO/FIXME/HACK/BUG Markers

**Production Code Issues:**
- **dashboard-prototype/scripts/mango_syslog_sync.py** (Line 67): Debug print statement that should be removed from production
  - `print(f"[DEBUG] Received from {addr}: {data}", flush=True)`

**Library Code:** (Not actionable - third-party dependencies)
- Multiple TODO comments in FastAPI, Uvicorn, and other libraries
- These are framework-level issues, not application code

---

## 📊 SUMMARY STATISTICS

- **Critical Security Issues:** 8 (immediate action required)
- **Code Quality Issues:** 1 (minor code duplication)
- **Import Issues:** 0 (excellent import hygiene)
- **Architecture Issues:** 5 (2 critical, 2 high, 1 low)
- **Code Debt Markers:** 1 (debug statement in production)
- **Total Files Requiring Updates:** 14 files

---

## 🎯 IMMEDIATE ACTION ITEMS

### Priority 1 (Critical - Security):
1. Replace all hardcoded credentials with environment variables
2. Update `.env.example` with all required variables
3. Implement credential validation on startup
4. Rotate exposed credentials immediately

### Priority 2 (High - Code Quality):
1. Remove duplicate HTML block in `c2_dashboard.py`
2. Remove debug print statement from `mango_syslog_sync.py`

### Priority 3 (Medium - Architecture):
1. Complete model definition conflict analysis
2. Implement model consolidation strategy
3. Establish data model governance

---

## 📋 COMPREHENSIVE REFACTORING PLAN

### Phase 1: Critical Security Fixes (Week 1)
**Objective:** Eliminate all hardcoded credentials and implement secure credential management

#### 1.1 Environment Variable Implementation
- Create comprehensive `.env` template with all identified secrets
- Update 8 files to use environment variables instead of hardcoded values
- Implement credential validation on application startup
- Add secret rotation procedures

**Files to Update:**
- `sz_auto_pair.py` - Move `VERIFIED_TOKEN` to env var
- `apply_migration.py` - Use `POSTGRES_PASSWORD` from env
- `sanitize_and_ingest.py` - Use `POSTGRES_PASSWORD` from env
- `watchtower_mcp_cli.py` - Move `TOKEN` to env var
- `dashboard-prototype/scripts/recon_datastore.py` - Use env vars
- `dashboard-prototype/scripts/interrogate_monitor.py` - Move `TOKEN` to env
- `dashboard-prototype/deep-osint-expert/scripts/shodan_*.py` - Move `API_KEY` to env

**Success Criteria:**
- No hardcoded credentials in any production code
- All credentials loaded from environment variables
- Application fails gracefully if required credentials missing

### Phase 2: Database Schema Standardization (Week 2)
**Objective:** Resolve critical database column naming conflicts

#### 2.1 Schema Migration
- Decide on standard column name: `target` (recommended for consistency)
- Create migration script to rename `subject_id` to `target`
- Update all INSERT/SELECT statements across codebase
- Test migration on development database first

**Files to Update:**
- `apply_migration.py` - Update schema definition
- `scripts/recon_datastore.py` - Update INSERT statement
- `dashboard-prototype/scripts/recon_datastore.py` - Update INSERT statement
- `sanitize_and_ingest.py` - Standardize column order
- `query_db.py` - Update SELECT statement

**Success Criteria:**
- All database operations use consistent column names
- Migration script tested and documented
- No INSERT/SELECT failures

### Phase 3: Model Consolidation (Week 3-4)
**Objective:** Centralize and standardize all data models

#### 3.1 Create Shared Models Module
```
D:\SwayZone_Ops/
├── models/
│   ├── __init__.py
│   ├── api_models.py          # API request/response models
│   ├── database_models.py     # Database schema definitions
│   ├── dossier_models.py      # Intelligence/extraction schemas
│   └── telemetry_models.py    # Telemetry and monitoring models
```

#### 3.2 Resolve TelemetryPayload Conflict
- Create unified `TelemetryPayload` model with all required fields
- Update both conflicting files to import from shared module
- Add backward compatibility layer for API versioning

#### 3.3 Standardize Dossier Schema
- Create unified dossier schema in `dossier_models.py`
- Update all extraction scripts to use consistent field names
- Add schema validation for all dossier operations
- Implement migration for existing dossier data

#### 3.4 Consolidate TypeScript Interfaces
- Choose `WatchtowerStats` as standard interface name
- Update both TypeScript files to use consistent naming
- Add type compatibility tests

**Files to Update:**
- `watchtower_c2_api_backend.py` - Import shared models
- `cli_c2.py` - Use unified dossier schema
- `batch_extract.py` - Use unified dossier schema
- `extract_cli.py` - Use unified dossier schema
- `types.ts` - Rename interface
- `watchtower_react_gui/src/types.ts` - Ensure consistency

**Success Criteria:**
- All models centralized in shared module
- No duplicate model definitions
- Type compatibility across all components
- Comprehensive model documentation

### Phase 4: Code Quality Improvements (Week 5)
**Objective:** Remove code duplication and improve maintainability

#### 4.1 Remove Duplicate Code
- Delete duplicate `EXOCORTEX_HUD_HTML` block in `c2_dashboard.py`
- Remove debug print statement from `mango_syslog_sync.py`
- Consolidate duplicate prototype files

#### 4.2 Update IP Validation
- Replace insecure string matching in prototype files
- Implement consistent subnet validation across all files
- Add IP validation unit tests

**Files to Update:**
- `c2_dashboard.py` - Remove duplicate HTML block
- `dashboard-prototype/scripts/mango_syslog_sync.py` - Remove debug print
- `dashboard-prototype/watchtower_c2_api_backend.py` - Fix IP validation
- `dashboard-prototype/admin_api.py` - Fix IP validation

**Success Criteria:**
- No code duplication
- Consistent security validation across all files
- All debug statements removed from production code

### Phase 5: Testing and Validation (Week 6)
**Objective:** Ensure all changes work correctly and don't break existing functionality

#### 5.1 Integration Testing
- Test all API endpoints with new model schemas
- Verify database operations with updated schema
- Test credential loading and validation
- Validate TypeScript type compatibility

#### 5.2 Regression Testing
- Run existing test suite
- Add new tests for consolidated models
- Test backward compatibility where needed
- Performance testing for database operations

#### 5.3 Documentation Updates
- Update API documentation with new schemas
- Document environment variable requirements
- Create migration guide for database changes
- Update developer onboarding documentation

**Success Criteria:**
- All tests passing
- No regressions in existing functionality
- Comprehensive documentation updated
- Smooth deployment process

### Phase 6: Cleanup and Optimization (Week 7)
**Objective:** Remove obsolete code and optimize performance

#### 6.1 Remove Prototype Duplicates
- Archive or remove duplicate files in `dashboard-prototype/`
- Update references to use production versions
- Clean up unused dependencies

#### 6.2 Performance Optimization
- Optimize database queries with new schema
- Implement caching for frequently accessed models
- Add performance monitoring

**Success Criteria:**
- No duplicate code in repository
- Improved performance metrics
- Clean repository structure

---

## 📅 IMPLEMENTATION TIMELINE

| Phase | Duration | Priority | Dependencies |
|-------|----------|----------|--------------|
| Phase 1: Security Fixes | Week 1 | CRITICAL | None |
| Phase 2: Database Schema | Week 2 | CRITICAL | Phase 1 |
| Phase 3: Model Consolidation | Weeks 3-4 | HIGH | Phase 2 |
| Phase 4: Code Quality | Week 5 | MEDIUM | Phase 3 |
| Phase 5: Testing | Week 6 | HIGH | Phase 4 |
| Phase 6: Cleanup | Week 7 | LOW | Phase 5 |

**Total Timeline:** 7 weeks for complete refactoring

---

## 🎯 SUCCESS METRICS

### Security Metrics
- 0 hardcoded credentials in production code
- 100% credential loading from environment variables
- All security validations using proper methods

### Code Quality Metrics
- 0 duplicate model definitions
- 0 duplicate code blocks
- 100% import usage efficiency (maintained)

### Architecture Metrics
- 100% model consistency across components
- 0 database schema conflicts
- 100% TypeScript type compatibility

### Performance Metrics
- Database query performance maintained or improved
- API response times maintained or improved
- No memory leaks from model consolidation

---

## ⚠️ RISK MITIGATION

### High-Risk Changes
1. **Database Schema Migration**
   - **Risk:** Data loss or corruption
   - **Mitigation:** Full backup before migration, test on dev environment, rollback plan

2. **Model Consolidation**
   - **Risk:** Breaking existing API contracts
   - **Mitigation:** Version API endpoints, backward compatibility layer, gradual rollout

3. **Credential Management**
   - **Risk:** Application startup failures
   - **Mitigation:** Graceful degradation, clear error messages, documentation

### Rollback Plan
- Database migrations: Revert to previous schema version
- Model changes: Keep old models as deprecated for 1 version
- Credential changes: Revert to hardcoded values as emergency fallback

---

## 📝 NOTES

- **System Files:** No modifications to virtual environment files (`.venv`, `.venv_v4`)
- **Third-Party Code:** Library TODO comments not addressed (framework responsibility)
- **Archive Files:** Takeout directory treated as read-only historical data
- **Prototype Directory:** Changes limited to security fixes, major refactoring in production code only

---

**Report Status:** ✅ **COMPLETE**  
**Total Issues Identified:** 15 (8 security, 5 architecture, 1 code quality, 1 code debt)  
**Files Requiring Updates:** 14 files  
**Estimated Refactoring Effort:** 7 weeks  
**Risk Level:** MEDIUM (with proper mitigation)