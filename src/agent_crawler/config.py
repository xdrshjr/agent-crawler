"""Configuration management for agent-crawler.

Supports YAML/JSON configuration files with automatic creation of default config.
Config file location: ~/.config/agent-crawler/config.yaml
"""

import os
import json
import yaml
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, Any, Literal, Tuple


# Default configuration path
DEFAULT_CONFIG_PATH = str(Path.home() / ".config" / "agent-crawler" / "config.yaml")


class ConfigError(Exception):
    """Configuration-related error."""
    pass


DEFAULT_CONFIG = {
    "default_engine": "auto",
    "default_provider": "openai",
    "default_summary_level": "medium",
    "auto_fallback": True,
    "request_timeout": 30,
    "max_retries": 3,
    "output_dir": "~/agent_crawler-output",
    "filename_template": "{slug}_{timestamp}.md",
    "jina_api_key": "",
    "brave_api_key": "",
    "openai_api_key": "",
    "claude_api_key": "",
    "llm": {
        "provider": "openai",
        "model": "gpt-4o-mini",
        "openai": {
            "api_key": "",
            "model": "gpt-4o-mini"
        },
        "claude": {
            "api_key": "",
            "model": "claude-3-haiku-20240307"
        }
    },
    "crawler": {
        "default_engine": "auto",
        "jina_timeout": 10,
        "puppeteer_timeout": 30,
        "auto_fallback": True
    },
    "search": {
        "brave": {
            "api_key": ""
        }
    },
    "output": {
        "dir": "~/agent_crawler-output",
        "filename_template": "{slug}_{timestamp}.md"
    }
}


def get_config_path() -> str:
    """Get the configuration file path.
    
    Returns:
        Path to config file (from env var or default)
    """
    return os.environ.get('AGENT_CRAWLER_CONFIG', DEFAULT_CONFIG_PATH)


def _merge_with_env(config: Dict[str, Any]) -> Dict[str, Any]:
    """Merge config with environment variables.
    
    Environment variables override file config values.
    
    Args:
        config: Configuration dictionary from file
        
    Returns:
        Merged configuration
    """
    result = config.copy()
    
    # Map environment variables to config keys
    env_mapping_flat = {
        'OPENAI_API_KEY': 'openai_api_key',
        'BRAVE_API_KEY': 'brave_api_key',
        'CLAUDE_API_KEY': 'claude_api_key',
        'JINA_API_KEY': 'jina_api_key',
        'AGENT_CRAWLER_DEFAULT_ENGINE': 'default_engine',
        'AGENT_CRAWLER_DEFAULT_PROVIDER': 'default_provider',
        'AGENT_CRAWLER_OUTPUT_DIR': 'output_dir',
    }
    
    for env_var, key in env_mapping_flat.items():
        value = os.environ.get(env_var)
        if value:
            result[key] = value
    
    # Also handle nested structure
    env_mapping_nested = {
        'OPENAI_API_KEY': ['llm', 'openai', 'api_key'],
        'OPENAI_BASE_URL': ['llm', 'openai', 'base_url'],
        'CLAUDE_API_KEY': ['llm', 'claude', 'api_key'],
        'BRAVE_API_KEY': ['search', 'brave', 'api_key'],
        'JINA_API_KEY': ['crawler', 'jina_api_key'],
        'AGENT_CRAWLER_DEFAULT_ENGINE': ['crawler', 'default_engine'],
        'AGENT_CRAWLER_DEFAULT_PROVIDER': ['llm', 'provider'],
        'AGENT_CRAWLER_OUTPUT_DIR': ['output', 'dir'],
    }
    
    for env_var, key_path in env_mapping_nested.items():
        value = os.environ.get(env_var)
        if value:
            current = result
            for key in key_path[:-1]:
                if key not in current:
                    current[key] = {}
                current = current[key]
            current[key_path[-1]] = value
    
    return result


def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """Load configuration from file.
    
    Creates default config if file doesn't exist.
    
    Args:
        config_path: Path to config file (uses default if None)
        
    Returns:
        Configuration dictionary
        
    Raises:
        ConfigError: If config cannot be loaded or parsed
    """
    path = config_path or get_config_path()
    
    if not os.path.exists(path):
        return create_default_config(path)
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if not content.strip():
            return DEFAULT_CONFIG.copy()
        
        # Try YAML first, then JSON
        if path.endswith(('.yaml', '.yml')):
            try:
                data = yaml.safe_load(content)
                if data is None:
                    data = {}
            except yaml.YAMLError as e:
                raise ConfigError(f"Failed to parse YAML config: {e}")
        else:
            try:
                data = json.loads(content)
            except json.JSONDecodeError:
                try:
                    data = yaml.safe_load(content) or {}
                except yaml.YAMLError as e:
                    raise ConfigError(f"Failed to parse config: {e}")
        
        # Merge with defaults to ensure all keys exist
        merged = DEFAULT_CONFIG.copy()
        _deep_update(merged, data)
        
        # Merge with environment variables
        merged = _merge_with_env(merged)
        
        # Validate the config
        validate_config(merged)
        
        return merged
        
    except ConfigError:
        raise
    except PermissionError as e:
        raise ConfigError(f"Permission denied reading config: {e}")
    except Exception as e:
        raise ConfigError(f"Failed to load config: {e}")


def _deep_update(base: Dict[str, Any], update: Dict[str, Any]) -> None:
    """Recursively update nested dictionaries."""
    for key, value in update.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_update(base[key], value)
        else:
            base[key] = value


def create_default_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """Create and save default configuration.
    
    Args:
        config_path: Path to save config (uses default if None)
        
    Returns:
        Default configuration dictionary
    """
    path = config_path or get_config_path()
    default_config_copy = DEFAULT_CONFIG.copy()
    
    # Ensure directory exists
    try:
        dir_path = os.path.dirname(path)
        if dir_path:
            os.makedirs(dir_path, exist_ok=True)
    except OSError:
        return default_config_copy
    
    # Determine format from extension and write
    try:
        if path.endswith('.json'):
            content = json.dumps(default_config_copy, indent=2)
        else:
            content = _generate_config_yaml_with_docs()
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
            
    except (IOError, OSError):
        pass
    
    return default_config_copy


def _generate_config_yaml_with_docs() -> str:
    """Generate YAML config file with documentation comments."""
    content = '''# Agent Crawler Configuration
# ===========================
#
# Environment Variables (take precedence over this file):
#   OPENAI_API_KEY      - OpenAI API key
#   CLAUDE_API_KEY      - Anthropic API key  
#   JINA_API_KEY        - Jina AI API key (optional)
#
# Get API keys:
#   OpenAI:   https://platform.openai.com/api-keys
#   Claude:   https://console.anthropic.com/settings/keys
#

# LLM Configuration
llm:
  provider: openai
  model: gpt-4o-mini
  
  openai:
    api_key: ""
    model: gpt-4o-mini
  
  claude:
    api_key: ""
    model: claude-3-haiku-20240307

# Crawler Configuration
crawler:
  default_engine: auto
  jina_timeout: 10
  puppeteer_timeout: 30
  auto_fallback: true

# Output Configuration
output:
  dir: ~/agent_crawler-output
  filename_template: "{slug}_{timestamp}.md"
'''
    return content


def validate_config(config: Dict[str, Any]) -> None:
    """Validate configuration values.
    
    Args:
        config: Configuration dictionary to validate
        
    Raises:
        ConfigError: If configuration is invalid
    """
    valid_engines = ['auto', 'jina', 'puppeteer']
    engine = config.get('crawler', {}).get('default_engine') or config.get('default_engine', 'auto')
    if engine not in valid_engines:
        raise ConfigError(f"Invalid engine: {engine}. Must be one of: {', '.join(valid_engines)}")
    
    valid_providers = ['openai', 'claude']
    provider = config.get('llm', {}).get('provider') or config.get('default_provider', 'openai')
    if provider not in valid_providers:
        raise ConfigError(f"Invalid provider: {provider}. Must be one of: {', '.join(valid_providers)}")
    
    valid_levels = ['raw', 'brief', 'medium', 'detailed']
    level = config.get('default_summary_level', 'medium')
    if level not in valid_levels:
        raise ConfigError(f"Invalid summary level: {level}. Must be one of: {', '.join(valid_levels)}")


def update_config(key: str, value: Any, config_path: Optional[str] = None) -> bool:
    """Update a configuration value.
    
    Args:
        key: Configuration key (supports dot notation for nested keys)
        value: New value
        config_path: Path to config file
        
    Returns:
        True if update successful
        
    Raises:
        ConfigError: If key is invalid or update fails
    """
    config = load_config(config_path)
    
    # Handle nested keys with dot notation
    keys = key.split('.')
    current = config
    
    for k in keys[:-1]:
        if k not in current:
            current[k] = {}
        current = current[k]
    
    current[keys[-1]] = value
    
    # Save back to file
    path = config_path or get_config_path()
    try:
        if path.endswith('.json'):
            content = json.dumps(config, indent=2)
        else:
            content = yaml.dump(
                config,
                default_flow_style=False,
                allow_unicode=True,
                sort_keys=False
            )
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return True
        
    except (IOError, OSError) as e:
        raise ConfigError(f"Failed to save config: {e}")


@dataclass
class ConfigData:
    """Typed configuration dataclass for type-safe access."""
    
    llm_provider: str = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = ""
    claude_api_key: str = ""
    claude_model: str = "claude-3-haiku-20240307"
    brave_api_key: str = ""
    default_engine: str = "auto"
    jina_timeout: int = 10
    puppeteer_timeout: int = 30
    output_dir: str = "~/agent_crawler-output"
    filename_template: str = "{slug}_{timestamp}.md"
    _raw_config: Dict[str, Any] = field(default_factory=dict)
    
    @classmethod
    def from_dict(cls, config: Dict[str, Any]) -> "ConfigData":
        """Create ConfigData from dictionary."""
        openai_key = (
            os.environ.get("OPENAI_API_KEY") or
            config.get("llm", {}).get("openai", {}).get("api_key", "") or
            config.get("openai_api_key", "")
        )
        openai_base_url = (
            os.environ.get("OPENAI_BASE_URL") or
            config.get("llm", {}).get("openai", {}).get("base_url", "") or
            config.get("openai_base_url", "")
        )
        openai_model = (
            os.environ.get("OPENAI_MODEL") or
            config.get("llm", {}).get("openai", {}).get("model", "gpt-4o-mini") or
            "gpt-4o-mini"
        )
        claude_key = (
            os.environ.get("CLAUDE_API_KEY") or
            config.get("llm", {}).get("claude", {}).get("api_key", "") or
            config.get("claude_api_key", "")
        )
        
        instance = cls(
            llm_provider=config.get('llm', {}).get('provider', 'openai'),
            openai_api_key=openai_key,
            openai_model=openai_model,
            openai_base_url=openai_base_url,
            claude_api_key=claude_key,
            claude_model=config.get('llm', {}).get('claude', {}).get('model', 'claude-3-haiku-20240307'),
            brave_api_key=config.get('search', {}).get('brave', {}).get('api_key', ''),
            default_engine=config.get('crawler', {}).get('default_engine', 'auto'),
            jina_timeout=config.get('crawler', {}).get('jina_timeout', 10),
            puppeteer_timeout=config.get('crawler', {}).get('puppeteer_timeout', 30),
            output_dir=config.get('output', {}).get('dir', '~/agent_crawler-output'),
            filename_template=config.get('output', {}).get('filename_template', '{slug}_{timestamp}.md'),
        )
        instance._raw_config = config
        return instance
    
    @classmethod
    def from_file(cls, path: str) -> "ConfigData":
        """Load ConfigData from file."""
        config = load_config(path)
        return cls.from_dict(config)
    
    def get_llm_config(self) -> Dict[str, str]:
        """Get LLM configuration for current provider."""
        if self.llm_provider == "openai":
            return {"api_key": self.openai_api_key, "model": self.openai_model}
        else:
            return {"api_key": self.claude_api_key, "model": self.claude_model}
    
    def has_api_key(self, provider: Optional[str] = None) -> bool:
        """Check if API key is available for a provider."""
        provider = provider or self.llm_provider
        if provider == "openai":
            return bool(self.openai_api_key)
        elif provider == "claude":
            return bool(self.claude_api_key)
        return False
    
    def get_api_key_error(self, provider: Optional[str] = None) -> str:
        """Get helpful error message for missing API key."""
        provider = provider or self.llm_provider
        if provider == "openai":
            return """OpenAI API key not found.

To fix this:
1. Set environment variable: export OPENAI_API_KEY=your-key
2. Or run: agent-crawl config set llm.openai.api_key your-key

Get your API key: https://platform.openai.com/api-keys"""
        else:
            return """Claude API key not found.

To fix this:
1. Set environment variable: export CLAUDE_API_KEY=your-key
2. Or run: agent-crawl config set llm.claude.api_key your-key

Get your API key: https://console.anthropic.com/settings/keys"""


def get_config(config_path: Optional[str] = None) -> ConfigData:
    """Get configuration as typed ConfigData.
    
    Args:
        config_path: Optional custom config file path
        
    Returns:
        ConfigData instance
    """
    config_dict = load_config(config_path)
    return ConfigData.from_dict(config_dict)
