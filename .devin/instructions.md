# Devin Execution Directives for SwayZone Ops

1. Environment: Windows PowerShell (.venv active). Do NOT use Unix-native commands (e.g., `grep`, `ls`). Use `rg`, `Select-String`, or `Get-ChildItem`.
2. Git Mutations: NEVER use `git filter-branch`. Use `git-filter-repo` for repository history rewriting.
3. Pre-Push Check: Always audit object sizes (`>50MB`) and execute `gitleaks detect` before pushing to remote `origin`.
4. Workspace Isolation: Perform all operations inside `D:\SwayZone_Ops`. Do NOT create duplicate workspace directories.
