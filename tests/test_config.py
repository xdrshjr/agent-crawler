"""
Tests for configuration loading and management.
"""

import pytest
from unittest.mock import patch, mock_open, MagicMock
import os
import yaml


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def sample_config():
    """Sample valid configuration."""
    return {
        "default_engine": "jina",
        "jina_api_key": "test-jina-key",
        "openai_api_key": "test-openai-key",
        "claude_api_key": "test-claude-key",
        "default_provider": "openai",
        "default_summary_level": "medium",
        "output_dir": "./summaries",
        "auto_fallback": True,
        "request_timeout": 30,
        "max_retries": 3
    }


@pytest.fixture
def config_file_content(sample_config):
    """YAML content of sample config."""
    return yaml.dump(sample_config)


# ============================================================================
# Load Config Tests
# ============================================================================

def test_load_existing_config(config_file_content, sample_config):
    """Test loading an existing configuration file."""
    from config import load_config
    
    with patch('builtins.open', mock_open(read_data=config_file_content)), \
         patch('os.path.exists') as mock_exists:
        
        mock_exists.return_value = True
        
        config = load_config("/fake/path/config.yaml")
        
        assert config is not None
        assert config['default_engine'] == sample_config['default_engine']
        assert config['jina_api_key'] == sample_config['jina_api_key']
        assert config['openai_api_key'] == sample_config['openai_api_key']


def test_load_existing_config_default_path():
    """Test loading config from default path."""
    from config import load_config, DEFAULT_CONFIG_PATH
    
    with patch('builtins.open', mock_open(read_data="default_engine: jina\n")), \
         patch('os.path.exists') as mock_exists:
        
        mock_exists.return_value = True
        
        config = load_config()
        
        assert config is not None
        mock_exists.assert_called_with(DEFAULT_CONFIG_PATH)


def test_load_nonexistent_config_creates_default():
    """Test that loading non-existent config creates default."""
    from config import load_config, create_default_config
    
    with patch('os.path.exists') as mock_exists, \
         patch('config.create_default_config') as mock_create:
        
        mock_exists.return_value = False
        mock_create.return_value = {
            "default_engine": "jina",
            "auto_fallback": True
        }
        
        config = load_config("/fake/path/config.yaml")
        
        assert config is not None
        mock_create.assert_called_once()


def test_load_config_invalid_yaml():
    """Test loading config with invalid YAML."""
    from config import load_config, ConfigError
    
    with patch('builtins.open', mock_open(read_data="invalid: yaml: content: [")), \
         patch('os.path.exists') as mock_exists:
        
        mock_exists.return_value = True
        
        with pytest.raises(ConfigError) as exc_info:
            load_config("/fake/path/config.yaml")
        
        assert "yaml" in str(exc_info.value).lower() or "parse" in str(exc_info.value).lower()


def test_load_config_permission_error():
    """Test loading config with permission error."""
    from config import load_config, ConfigError
    
    with patch('builtins.open', side_effect=PermissionError("Permission denied")), \
         patch('os.path.exists') as mock_exists:
        
        mock_exists.return_value = True
        
        with pytest.raises(ConfigError) as exc_info:
            load_config("/fake/path/config.yaml")
        
        assert "permission" in str(exc_info.value).lower()


# ============================================================================
# Create Default Config Tests
# ============================================================================

def test_create_default_config():
    """Test creating default configuration."""
    from config import create_default_config
    
    with patch('os.makedirs') as mock_makedirs, \
         patch('builtins.open', mock_open()) as mock_file, \
         patch('os.path.dirname') as mock_dirname:
        
        mock_dirname.return_value = "/fake/config/dir"
        
        config = create_default_config("/fake/path/config.yaml")
        
        assert config is not None
        assert 'default_engine' in config
        assert 'auto_fallback' in config
        mock_makedirs.assert_called_once_with("/fake/config/dir", exist_ok=True)
        mock_file.assert_called_once()


def test_create_default_config_values():
    """Test that default config has correct default values."""
    from config import create_default_config, DEFAULT_CONFIG
    
    with patch('os.makedirs'), \
         patch('builtins.open', mock_open()), \
         patch('os.path.dirname'):
        
        config = create_default_config("/fake/path/config.yaml")
        
        assert config['default_engine'] == 'jina'
        assert config['default_provider'] == 'openai'
        assert config['default_summary_level'] == 'medium'
        assert config['auto_fallback'] is True
        assert config['request_timeout'] == 30
        assert config['max_retries'] == 3


# ============================================================================
# Config Validation Tests
# ============================================================================

def test_config_validation_valid(sample_config):
    """Test validation with valid configuration."""
    from config import validate_config
    
    # Should not raise
    validate_config(sample_config)


def test_config_validation_missing_required():
    """Test validation with missing required fields."""
    from config import validate_config, ConfigError
    
    invalid_config = {
        # Missing required fields
        "output_dir": "./summaries"
    }
    
    with pytest.raises(ConfigError) as exc_info:
        validate_config(invalid_config)
    
    assert "required" in str(exc_info.value).lower() or "missing" in str(exc_info.value).lower()


def test_config_validation_invalid_engine():
    """Test validation with invalid engine value."""
    from config import validate_config, ConfigError
    
    invalid_config = {
        "default_engine": "invalid_engine",
        "jina_api_key": "test",
        "openai_api_key": "test",
        "auto_fallback": True
    }
    
    with pytest.raises(ConfigError) as exc_info:
        validate_config(invalid_config)
    
    assert "engine" in str(exc_info.value).lower() or "invalid" in str(exc_info.value).lower()


def test_config_validation_invalid_provider():
    """Test validation with invalid provider value."""
    from config import validate_config, ConfigError
    
    invalid_config = {
        "default_engine": "jina",
        "jina_api_key": "test",
        "openai_api_key": "test",
        "default_provider": "invalid_provider",
        "auto_fallback": True
    }
    
    with pytest.raises(ConfigError) as exc_info:
        validate_config(invalid_config)
    
    assert "provider" in str(exc_info.value).lower()


def test_config_validation_invalid_summary_level():
    """Test validation with invalid summary level."""
    from config import validate_config, ConfigError
    
    invalid_config = {
        "default_engine": "jina",
        "jina_api_key": "test",
        "openai_api_key": "test",
        "default_summary_level": "invalid_level",
        "auto_fallback": True
    }
    
    with pytest.raises(ConfigError) as exc_info:
        validate_config(invalid_config)
    
    assert "summary" in str(exc_info.value).lower() or "level" in str(exc_info.value).lower()


def test_config_validation_negative_timeout():
    """Test validation with negative timeout."""
    from config import validate_config, ConfigError
    
    invalid_config = {
        "default_engine": "jina",
        "jina_api_key": "test",
        "request_timeout": -1,
        "auto_fallback": True
    }
    
    with pytest.raises(ConfigError) as exc_info:
        validate_config(invalid_config)
    
    assert "timeout" in str(exc_info.value).lower() or "negative" in str(exc_info.value).lower()


def test_config_validation_wrong_type():
    """Test validation with wrong types."""
    from config import validate_config, ConfigError
    
    invalid_config = {
        "default_engine": "jina",
        "jina_api_key": "test",
        "auto_fallback": "yes",  # Should be bool
    }
    
    with pytest.raises(ConfigError) as exc_info:
        validate_config(invalid_config)
    
    assert "type" in str(exc_info.value).lower() or "boolean" in str(exc_info.value).lower()


# ============================================================================
# Update Config Tests
# ============================================================================

def test_update_config_value():
    """Test updating a configuration value."""
    from config import update_config, load_config
    
    with patch('config.load_config') as mock_load, \
         patch('builtins.open', mock_open()) as mock_file, \
         patch('yaml.safe_dump') as mock_yaml_dump:
        
        mock_load.return_value = {"default_engine": "jina"}
        
        result = update_config("default_engine", "puppeteer", "/fake/config.yaml")
        
        assert result is True
        mock_yaml_dump.assert_called_once()
        # Check that the new value was in the dumped config
        call_args = mock_yaml_dump.call_args
        config_arg = call_args[0][0] if call_args[0] else call_args[1].get('data')
        if config_arg:
            assert config_arg.get('default_engine') == 'puppeteer'


def test_update_config_nested_value():
    """Test updating a nested configuration value."""
    from config import update_config
    
    with patch('config.load_config') as mock_load, \
         patch('builtins.open', mock_open()), \
         patch('yaml.safe_dump') as mock_yaml_dump:
        
        mock_load.return_value = {"logging": {"level": "info"}}
        
        update_config("logging.level", "debug", "/fake/config.yaml")
        
        call_args = mock_yaml_dump.call_args
        config_arg = call_args[0][0] if call_args[0] else call_args[1].get('data')
        if config_arg:
            assert config_arg.get('logging', {}).get('level') == 'debug'


def test_update_config_invalid_key():
    """Test updating with invalid configuration key."""
    from config import update_config, ConfigError
    
    with patch('config.load_config') as mock_load:
        mock_load.return_value = {"default_engine": "jina"}
        
        with pytest.raises(ConfigError):
            update_config("invalid_key", "value", "/fake/config.yaml")


# ============================================================================
# Environment Variable Tests
# ============================================================================

def test_config_from_environment_variables():
    """Test loading config values from environment variables."""
    from config import load_config_with_env
    
    env_vars = {
        'WEBCRAWLER_JINA_API_KEY': 'env-jina-key',
        'WEBCRAWLER_OPENAI_API_KEY': 'env-openai-key',
        'WEBCRAWLER_DEFAULT_ENGINE': 'puppeteer'
    }
    
    with patch.dict(os.environ, env_vars, clear=False), \
         patch('config.load_config') as mock_load:
        
        mock_load.return_value = {
            "jina_api_key": "file-jina-key",
            "openai_api_key": "file-openai-key",
            "default_engine": "jina"
        }
        
        config = load_config_with_env("/fake/config.yaml")
        
        # Environment variables should override file values
        assert config['jina_api_key'] == 'env-jina-key'
        assert config['openai_api_key'] == 'env-openai-key'
        assert config['default_engine'] == 'puppeteer'


def test_config_environment_override_priority():
    """Test that env vars take priority over file config."""
    from config import merge_config_with_env
    
    file_config = {
        "jina_api_key": "from-file",
        "only_in_file": "value"
    }
    
    env_vars = {
        'WEBCRAWLER_JINA_API_KEY': 'from-env'
    }
    
    with patch.dict(os.environ, env_vars, clear=False):
        result = merge_config_with_env(file_config)
        
        assert result['jina_api_key'] == 'from-env'
        assert result['only_in_file'] == 'value'


# ============================================================================
# Config Path Tests
# ============================================================================

def test_get_config_path():
    """Test getting the configuration file path."""
    from config import get_config_path
    
    with patch.dict(os.environ, {'WEBCRAWLER_CONFIG': '/custom/config.yaml'}):
        path = get_config_path()
        assert path == '/custom/config.yaml'


def test_get_config_path_default():
    """Test getting default configuration file path."""
    from config import get_config_path, DEFAULT_CONFIG_PATH
    
    with patch.dict(os.environ, {}, clear=True):
        path = get_config_path()
        assert path == DEFAULT_CONFIG_PATH
