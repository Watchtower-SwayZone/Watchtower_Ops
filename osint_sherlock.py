import subprocess
import sys

# Subprocess call to the verified binary
cmd = [r'D:\Watchtower_Ops\.venv\Scripts\sherlock.exe', '--alias', '--vector', '--save-to-db']
subprocess.run(cmd, check=True)
