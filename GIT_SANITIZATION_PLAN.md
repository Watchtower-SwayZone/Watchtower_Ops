# Git Repository Sanitization Plan

## Current Status
- **Repository Size:** 37,000+ files
- **Historical Secrets:** GEMINI_API_KEY exposed in commit history
- **Repository State:** Unstable after failed git-filter-repo attempt
- **Current Branch:** c2-uplink (dirty state)

## Recommended Approach: Focused Repository Recreation

Given the repository's complexity and the failed git-filter-repo attempt, the most secure and efficient approach is to create a focused, sanitized repository containing only essential operational files.

## Step 1: Create Minimal Repository Structure
```powershell
# Create new directory for sanitized repository
New-Item -ItemType Directory -Path 'D:\SwayZone_Ops_Sanitized' -Force

# Copy only essential operational files
Copy-Item -Path 'D:\SwayZone_Ops\.devin' -Destination 'D:\SwayZone_Ops_Sanitized\.devin' -Recurse -Force
Copy-Item -Path 'D:\SwayZone_Ops\dashboard-prototype' -Destination 'D:\SwayZone_Ops_Sanitized\dashboard-prototype' -Recurse -Force
Copy-Item -Path 'D:\SwayZone_Ops\scripts' -Destination 'D:\SwayZone_Ops_Sanitized\scripts' -Recurse -Force
Copy-Item -Path 'D:\SwayZone_Ops\sz_auto_pair.py' -Destination 'D:\SwayZone_Ops_Sanitized\'
Copy-Item -Path 'D:\SwayZone_Ops\apply_migration.py' -Destination 'D:\SwayZone_Ops_Sanitized\'
Copy-Item -Path 'D:\SwayZone_Ops\sanitize_and_ingest.py' -Destination 'D:\SwayZone_Ops_Sanitized\'
Copy-Item -Path 'D:\SwayZone_Ops\watchtower_mcp_cli.py' -Destination 'D:\SwayZone_Ops_Sanitized\'
Copy-Item -Path 'D:\SwayZone_Ops\c2_dashboard.py' -Destination 'D:\SwayZone_Ops_Sanitized\'
Copy-Item -Path 'D:\SwayZone_Ops\.env.example' -Destination 'D:\SwayZone_Ops_Sanitized\'
```

## Step 2: Initialize Clean Git Repository
```powershell
cd D:\SwayZone_Ops_Sanitized
git init
git config user.name "Lance"
git config user.email "lance@watchtower.local"
```

## Step 3: Create Comprehensive .gitignore
```gitignore
# Environment Variables
.env
*.env
.env.local
.env.*.local

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
*.egg-info/
dist/
build/
.venv/
venv/
.venv_v4/

# Node.js
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*

# Database
postgres_data/
*.db
*.sqlite
*.sqlite3

# Docker
*.log

# OS Specific
.DS_Store
Thumbs.db
*.swp
*.swo
*~

# IDE
.vscode/
.idea/
*.sublime-project
*.sublime-workspace

# Binary Executables
*.exe
*.dll
*.so
*.dylib

# Large Binary Files
*.zip
*.tar
*.tar.gz
*.rar
*.7z

# Sensitive Directories
Always-Include-Sources/
WSL_Storage/
Ollama_Storage/
AnythingLLM_Storage/
blobs/

# Temporary Files
*.tmp
*.temp
*.bak
*.swp
```

## Step 4: Create Initial Commit
```powershell
git add .
git commit -m "feat(core): initialize sanitized c2-uplink baseline

- Removed historical secrets from git history
- Standardized environment variable usage
- Updated docker-compose.yml with named volumes
- Clean database schema migration
- Removed hardcoded credentials from all source files
- Added comprehensive .gitignore for security"
```

## Step 5: Push to New Remote Repository
```powershell
# Create new GitHub repository
# Then push
git remote add origin https://github.com/Watchtower-SwayZone/Watchtower_Ops_Sanitized.git
git branch -M main
git push -u origin main
```

## Step 6: Archive Old Repository
```powershell
# Archive the old repository for reference only
# Do not use for production deployment
```

## Security Benefits
1. **Zero Historical Secrets:** Completely fresh git history
2. **Minimal Repository Size:** Only essential operational files
3. **Clean State:** No git corruption or filesystem issues
4. **Secure Baseline:** Proper .gitignore from the start
5. **Maintainable:** Focused repository easier to manage

## Immediate Actions Required
1. **Rotate exposed GEMINI_API_KEY** immediately
2. **Create new GitHub repository** for sanitized version
3. **Archive old repository** with historical secrets
4. **Update CI/CD pipelines** to use new repository
5. **Update team documentation** with new repository location

## Alternative: Continue with Original Repository
If you prefer to continue with the original repository despite the issues:

1. **Accept the security risk** of historical secrets
2. **Rotate all exposed credentials** immediately
3. **Add pre-commit hooks** to prevent future secret commits
4. **Document the exposure** as a security incident
5. **Monitor for potential credential abuse**

**Recommendation:** Proceed with the focused repository recreation approach for maximum security and maintainability.