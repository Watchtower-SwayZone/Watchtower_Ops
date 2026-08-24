#!/usr/bin/env python3
"""
SwayZone Cross-Platform Pre-Commit Secret Scanner
Executes regex path & key scanning on staged files without Win32/MinGW pipe hangs.
"""
import sys
import re
import subprocess

FORBIDDEN_PATHS = [
    r"\.env$",
    r".*token.*\.txt$",
    r".*\.pem$",
    r"client_secret.*\.json$",
]

SECRET_REGEXES = [
    (r"AIzaSy[A-Za-z0-9_-]{33}", "Google Gemini API Key"),
    (r"MTQ0[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27}", "Discord Bot Token"),
    (r"AKIA[0-9A-Z]{16}", "AWS Access Key"),
]

def get_staged_files():
    res = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"], 
                         capture_output=True, text=True)
    return [f for f in res.stdout.splitlines() if f.strip()]

def main():
    staged_files = get_staged_files()
    if not staged_files:
        sys.exit(0)

    errors = 0
    for file_path in staged_files:
        # Check forbidden path rules
        for pattern in FORBIDDEN_PATHS:
            if re.search(pattern, file_path, re.IGNORECASE):
                print(f"[!] BLOCK: Restricted path staged: {file_path}")
                errors += 1

        # Read staged content from Git index (Win32 safe)
        try:
            show_res = subprocess.run(["git", "show", f":{file_path}"], capture_output=True, text=True, encoding='utf-8', errors='ignore')
            content = show_res.stdout if show_res.stdout else ""
        except Exception as e:
            print(f"[!] WARNING: Could not read file '{file_path}': {e}")
            continue

        for regex, desc in SECRET_REGEXES:
            if content and re.search(regex, content):
                print(f"[!] CRITICAL: Staged file '{file_path}' contains signature: {desc}")
                errors += 1

    if errors > 0:
        print("[X] Commit aborted due to security policy violations.")
        sys.exit(1)

    print("[+] Pre-commit security verification passed.")
    sys.exit(0)

if __name__ == "__main__":
    main()