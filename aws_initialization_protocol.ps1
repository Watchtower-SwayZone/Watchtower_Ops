# [Environment: Host OS (OptiPlex) / PowerShell]

# 1. Verify AWS CLI Installation
aws --version

# 2. Configure Local Credentials
# Follow the prompt: 'aws configure'
# Input your IAM user Access Key ID and Secret Access Key
# Region: us-east-1 (or your preferred region)
# Output: json
aws configure

# 3. Verify Identity
aws sts get-caller-identity