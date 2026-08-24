# SwayZone Ops - Devin CLI Configuration

This directory contains the Devin CLI configuration for the SwayZone Ops project.

## Directory Structure

```
.devin/
├── config.json              # Main project configuration
├── config.local.json        # Local permissions configuration
├── hooks.json              # Command hooks and automation
├── .env.example            # Environment variables template
├── README.md               # This file
└── skills/                 # Project-specific skills
    ├── swayzone-ops/      # SwayZone operations skill
    ├── python-dev/        # Python development skill
    └── powershell-ops/    # PowerShell operations skill
```

## Configuration Files

### config.json
Main project configuration including:
- Project metadata
- Environment settings (Python, Node, Docker)
- Command hooks
- Path aliases
- Monitoring settings
- Enabled skills

### config.local.json
Local permissions configuration defining:
- Allowed executable commands
- File read/write/edit permissions
- Tool access controls

### hooks.json
Automation hooks for:
- Pre/post command execution
- Error handling
- Environment activation
- Logging

### .env.example
Template for environment variables:
- Discord bot configuration
- Ollama settings
- Database credentials
- API keys
- Development settings

## Skills

### swayzone-ops
Specialized skill for SwayZone tactical operations including:
- Telemetry system management
- Discord bot operations
- Mesh network monitoring
- Performance profiling
- Tactical ledger maintenance

### python-dev
Python development support including:
- Virtual environment management
- Dependency handling
- Framework support (FastAPI, Flask)
- Debugging and execution

### powershell-ops
PowerShell automation including:
- Script execution
- Task scheduling
- Windows administration
- System monitoring

## Setup Instructions

1. **Environment Variables**
   ```bash
   cp .devin/.env.example .env
   # Edit .env with your actual values
   ```

2. **Virtual Environments**
   The project uses two virtual environments:
   - `.venv` - Primary environment
   - `.venv_v4` - Secondary environment with FastAPI

3. **Skills Activation**
   Skills are automatically activated based on context and triggers.

## Usage

Devin CLI will automatically use this configuration when working in the SwayZone_Ops directory.

## Permissions

The current configuration allows:
- Python/Node/PowerShell execution
- Git operations
- Docker commands
- File operations on common development file types
- Directory navigation and listing

Modify `config.local.json` to adjust permissions as needed.