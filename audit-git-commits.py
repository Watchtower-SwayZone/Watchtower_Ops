#!/usr/bin/env python3
"""
Project Watchtower - Git Author & Commit Tree Verification Utility
Audits the current local Git repository's commit history to enforce author boundaries.
"""
import subprocess
import sys
import json
import os

# Define your organizational boundaries (the Git identity allowlist)
# Customize this dictionary to match authorized operators in your mesh network
AUTHORIZED_USERS = {
    "Lance": ["lance@watchtower.local", "lance.ops@gmail.com"],
    "NotebookLM": ["notebooklm@google.internal"],
    "AntigravityAgent": ["agy@google.internal", "agent@antigravity.google"]
}

# Standardize the flattened authorized email list for fast O(1) lookups
AUTHORIZED_EMAILS = {email.lower() for emails in AUTHORIZED_USERS.values() for email in emails}
AUTHORIZED_NAMES = {name.lower() for name in AUTHORIZED_USERS.keys()}

def run_command(cmd):
    try:
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"[-] Git command execution failed: {e.stderr.strip()}", file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print("[-] Critical error: 'git' executable not found on host path.", file=sys.stderr)
        sys.exit(1)

def check_git_repo():
    if not os.path.exists(".git"):
        # Check if we are inside a working tree sub-directory
        try:
            is_inside = run_command(["git", "rev-parse", "--is-inside-work-tree"])
            if is_inside != "true":
                raise ValueError("Not in a git work tree")
        except SystemExit:
            print("[-] CRITICAL: Active directory is not a Git repository.", file=sys.stderr)
            sys.exit(1)

def audit_commits(max_commits=100, enforce_gpg=False):
    check_git_repo()
    
    # Format placeholders:
    # %H  - Commit Hash
    # %an - Author Name
    # %ae - Author Email
    # %cn - Committer Name
    # %ce - Committer Email
    # %G? - GPG signature status (G=good, B=bad, U=untrusted, N=no signature)
    git_format = "%H|%an|%ae|%cn|%ce|%G?"
    
    log_output = run_command([
        "git", "log", 
        f"-n {max_commits}", 
        f"--format={git_format}"
    ])
    
    if not log_output:
        print("[+] Git repository history is empty. Zero commits analyzed.")
        return True

    violations = []
    commits = log_output.split("\n")
    
    print(f"[*] Auditing last {len(commits)} commits for Project Watchtower author invariants...")
    
    for commit_line in commits:
        if not commit_line.strip():
            continue
        
        parts = commit_line.split("|")
        if len(parts) != 6:
            continue
            
        commit_hash, author_name, author_email, committer_name, committer_email, gpg_status = parts
        
        # 1. Verify Author Email
        if author_email.lower() not in AUTHORIZED_EMAILS:
            violations.append({
                "hash": commit_hash,
                "type": "UNAUTHORIZED_AUTHOR_EMAIL",
                "details": f"Author email '{author_email}' is not in the system allowlist."
            })
            
        # 2. Verify Committer Email
        if committer_email.lower() not in AUTHORIZED_EMAILS:
            violations.append({
                "hash": commit_hash,
                "type": "UNAUTHORIZED_COMMITTER_EMAIL",
                "details": f"Committer email '{committer_email}' is not in the system allowlist."
            })
            
        # 3. Prevent Committer/Author Identity Hijacking / Discrepancies
        # Rebases can legitimately split Author and Committer, but complete identity mismatch
        # (different resolved owners) is flagged as suspicious.
        author_owner = None
        committer_owner = None
        for owner, emails in AUTHORIZED_USERS.items():
            if author_email.lower() in [e.lower() for e in emails]:
                author_owner = owner
            if committer_email.lower() in [e.lower() for e in emails]:
                committer_owner = owner
                
        if author_owner and committer_owner and author_owner != committer_owner:
            violations.append({
                "hash": commit_hash,
                "type": "IDENTITY_COLLISION",
                "details": f"Author owner '{author_owner}' and Committer owner '{committer_owner}' mismatch."
            })

        # 4. Cryptographic signature check (Optional verification)
        if enforce_gpg and gpg_status not in ["G", "U"]:
            violations.append({
                "hash": commit_hash,
                "type": "UNSIGNED_COMMIT",
                "details": f"Commit has signature status '{gpg_status}' instead of cryptographically verified (Good)."
            })

    # Process Audit Results
    if violations:
        print(f"\n[!] WARNING: {len(violations)} security violations identified in commit logs!\n")
        print(json.dumps(violations, indent=2))
        return False
    else:
        print("\n[+] SUCCESS: All analyzed commits conform to Project Watchtower author invariants.")
        return True

if __name__ == "__main__":
    # Configuration parameters
    ENFORCE_GPG_SIGNATURES = False  # Set to True to require signed commits
    MAX_AUDIT_DEPTH = 100          # History traversal limit
    
    success = audit_commits(max_commits=MAX_AUDIT_DEPTH, enforce_gpg=ENFORCE_GPG_SIGNATURES)
    if not success:
        sys.exit(1)
    sys.exit(0)
