"""
SwayZone Ops Central Configuration Module
Handles environment variable loading, validation, and secure access to configuration values.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from typing import Optional


class StartupError(Exception):
    """Raised when critical configuration is missing or invalid on startup."""
    pass


class Config:
    """Central configuration manager for SwayZone Ops."""
    
    def __init__(self, env_file: Optional[str] = None):
        """
        Initialize configuration by loading environment variables from .env file.
        
        Args:
            env_file: Optional path to .env file. If None, uses default .env in project root.
        """
        # Determine project root (directory containing this file)
        self.project_root = Path(__file__).parent.resolve()
        
        # Load .env file
        if env_file is None:
            env_file = self.project_root / ".env"
        
        load_dotenv(env_file)
        
        # Validate critical configuration on startup
        self._validate_critical_config()
    
    def _validate_critical_config(self):
        """Validate that all critical environment variables are present."""
        critical_vars = {
            'DB_PASSWORD': 'Database password is required for secure database connections',
            'MCP_TOKEN': 'MCP token is required for secure MCP server communication',
            'DISCORD_WEBHOOK_URL': 'Discord webhook URL is required for telemetry dispatch'
        }
        
        missing_vars = []
        for var_name, description in critical_vars.items():
            if not os.environ.get(var_name):
                missing_vars.append(f"  - {var_name}: {description}")
        
        if missing_vars:
            error_message = "CRITICAL: Missing required environment variables:\n" + "\n".join(missing_vars)
            error_message += f"\n\nPlease ensure these are set in your .env file at: {self.project_root / '.env'}"
            raise StartupError(error_message)
    
    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        Safely get environment variable value.
        
        Args:
            key: Environment variable name
            default: Default value if key not found
            
        Returns:
            Environment variable value or default
        """
        return os.environ.get(key, default)
    
    def get_required(self, key: str) -> str:
        """
        Get required environment variable, raise StartupError if missing.
        
        Args:
            key: Environment variable name
            
        Returns:
            Environment variable value
            
        Raises:
            StartupError: If environment variable is not set
        """
        value = os.environ.get(key)
        if not value:
            raise StartupError(f"Required environment variable '{key}' is not set")
        return value
    
    # Discord Configuration
    @property
    def discord_bot_token(self) -> str:
        return self.get('DISCORD_BOT_TOKEN', '')
    
    @property
    def discord_channel_id(self) -> str:
        return self.get('DISCORD_CHANNEL_ID', '')
    
    @property
    def discord_webhook_url(self) -> str:
        return self.get_required('DISCORD_WEBHOOK_URL')
    
    # Ollama Configuration
    @property
    def ollama_host(self) -> str:
        return self.get('OLLAMA_HOST', 'http://localhost:11434')
    
    @property
    def ollama_model(self) -> str:
        return self.get('OLLAMA_MODEL', 'dolphin-llama3:latest')
    
    # Database Configuration
    @property
    def db_host(self) -> str:
        return self.get('POSTGRES_HOST', '127.0.0.1')
    
    @property
    def db_port(self) -> str:
        return self.get('POSTGRES_PORT', '5432')
    
    @property
    def db_user(self) -> str:
        return self.get('POSTGRES_USER', 'watchtower_admin')
    
    @property
    def db_password(self) -> str:
        # Support both DB_PASSWORD and POSTGRES_PASSWORD for backward compatibility
        password = self.get('DB_PASSWORD') or self.get('POSTGRES_PASSWORD')
        if not password:
            raise StartupError('Database password is required (set DB_PASSWORD or POSTGRES_PASSWORD)')
        return password
    
    @property
    def db_name(self) -> str:
        return self.get('POSTGRES_DB', 'recon_data')
    
    @property
    def db_readonly_user(self) -> str:
        return self.get('POSTGRES_READONLY_USER', 'readonly_user')
    
    # MCP Configuration
    @property
    def mcp_token(self) -> str:
        return self.get_required('MCP_TOKEN')
    
    @property
    def mcp_port(self) -> int:
        return int(self.get('MCP_PORT', '50880'))
    
    # InfluxDB Configuration
    @property
    def influx_url(self) -> str:
        return self.get('INFLUX_URL', 'http://host.docker.internal:8086')
    
    @property
    def influx_token(self) -> str:
        return self.get('INFLUX_TOKEN', 'your-rotated-dashboard-token')
    
    @property
    def influx_org(self) -> str:
        return self.get('INFLUX_ORG', 'watchtower')
    
    @property
    def influx_bucket(self) -> str:
        return self.get('INFLUX_BUCKET', 'watchtower')
    
    # API Keys
    @property
    def gemini_api_key(self) -> str:
        return self.get('GEMINI_API_KEY', '')
    
    @property
    def firecrawl_api_key(self) -> str:
        return self.get('FIRECRAWL_API_KEY', '')
    
    @property
    def shodan_api_key(self) -> str:
        return self.get('SHODAN_API_KEY', '')
    
    # Development Settings
    @property
    def debug(self) -> bool:
        return self.get('DEBUG', 'false').lower() == 'true'
    
    @property
    def log_level(self) -> str:
        return self.get('LOG_LEVEL', 'info')


# Global configuration instance
_config: Optional[Config] = None


def get_config() -> Config:
    """
    Get the global configuration instance.
    
    Returns:
        Config instance
        
    Raises:
        StartupError: If configuration initialization fails
    """
    global _config
    if _config is None:
        _config = Config()
    return _config


def reload_config(env_file: Optional[str] = None) -> Config:
    """
    Reload configuration from specified .env file.
    
    Args:
        env_file: Optional path to .env file
        
    Returns:
        New Config instance
    """
    global _config
    _config = Config(env_file)
    return _config