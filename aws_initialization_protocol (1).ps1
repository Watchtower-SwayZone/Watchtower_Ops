# [Environment: Host OS (OptiPlex) / PowerShell]

# 1. Re-run configuration to correct the invalid region identifier
# Execute this in your Host OS terminal, NOT the .venv
aws configure

# When prompted, use these exact values:
# AWS Access Key ID: [KEEP EXISTING - Press Enter]
# AWS Secret Access Key: [KEEP EXISTING - Press Enter]
# Default region name: us-east-1
# Default output format: json

# 2. Verify identity with the corrected region endpoint
aws sts get-caller-identity