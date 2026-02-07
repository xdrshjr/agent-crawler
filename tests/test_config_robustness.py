"""
Tests for configuration loading robustness and edge cases.

QA Engineer 2 - Testing focus:
1. Config loading robustness
2. Environment variable handling
3. Invalid config scenarios
4. Config validation edge cases
"""

import pytest
from unittest.mock import patch, mock_open, MagicMock
import os
import json
import yaml

from agent_crawler.config import (
    load_config,
    create_default_config,
    validate_config,
    update_config,
    get_config_path,
    _merge_with_env,
    _deep_update,
    ConfigError,
    DEFAULT_CONFIG
)


# ============================================================================
# Config Loading Robustness Tests
# ============================================================================

class TestConfigLoadingRobustness:
    """Tests for robust config loading."""

    def test_load_empty_yaml_file(self):
        """Test loading empty YAML file."""
        with patch('builtins.open', mock_open(read_data="")), \
             patch('os.path.exists') as mock_exists:
            
            mock_exists.return_value = True
            
            config = load_config("/fake/config.yaml")
            
            # Should return defaults when file is empty
            assert 'default_engine' in config
            assert config['default_engine'] == 'auto'

    def test_load_whitespace_only_file(self):
        """Test loading file with only whitespace."""
        with patch('builtins.open', mock_open(read_data="   \n\t  ")), \
             patch('os.path.exists') as mock_exists:
            
            mock_exists.return_value = True
            
            config = load_config("/fake/config.yaml")
            
            assert 'default_engine' in config

    def test_load_yaml_with_comments(self):
        """Test loading YAML with comments."""
        yaml_content = """# This is a comment
default_engine: jina
# Another comment
output_dir: ./output
"""
        with patch('builtins.open', mock_open(read_data=yaml_content)), \
             patch('os.path.exists') as mock_exists:
            
            mock_exists.return_value = True
            
            config = load_config("/fake/config.yaml")
            
            assert config['default_engine'] == 'jina'
            assert config['output_dir'] == './output'

    def test_load_json_config(self):
        """Test loading JSON config file."""
        json_content = json.dumps({
            "default_engine": "puppeteer",
            "output_dir": "/custom/output"
        })
        
        with patch('builtins.open', mock_open(read_data=json_content)), \
             patch('os.path.exists') as mock_exists:
            
            mock_exists.return_value = True
            
            config = load_config("/fake/config.json")
            
            assert config['default_engine'] == 'puppeteer'

    def test_load_missing_file_creates_default(self):
        """Test loading missing file creates default config."""
        with patch('os.path.exists') as mock_exists, \
             patch('agent_crawler.config.create_default_config') as mock_create:
            
            mock_exists.return_value = False
            mock_create.return_value = DEFAULT_CONFIG.copy()
            
            config = load_config("/fake/config.yaml")
            
            mock_create.assert_called_once()
            assert config is not None

    def test_load_partial_config_merges_defaults(self):
        """Test partial config merges with defaults."""
        partial_config = """default_engine: puppeteer
# Other fields missing
"""
        with patch('builtins.open', mock_open(read_data=partial_config)), \
             patch('os.path.exists') as mock_exists:
            
            mock_exists.return_value = True
            
            config = load_config("/fake/config.yaml")
            
            assert config['default_engine'] == 'puppeteer'
            # Missing fields should have defaults
            assert 'output_dir' in config
            assert 'llm' in config

    def test_load_config_with_nested_structure(self):
        """Test loading config with nested structure."""
        nested_config = """llm:
  provider: claude
  openai:
    api_key: test-key
    model: gpt-4
crawler:
  default_engine: jina
  jina_timeout: 15
output:
  dir: ./custom-output
  filename_template: "{slug}.md"
"""
        with patch('builtins.open', mock_open(read_data=nested_config)), \
             patch('os.path.exists') as mock_exists:
            
            mock_exists.return_value = True
            
            config = load_config("/fake/config.yaml")
            
            assert config['llm']['provider'] == 'claude'
            assert config['llm']['openai']['api_key'] == 'test-key'
            assert config['crawler']['default_engine'] == 'jina'
            assert config['output']['dir'] == './custom-output'

    def test_load_config_permission_denied(self):
        """Test handling permission denied error."""
        with patch('builtins.open', side_effect=PermissionError("Permission denied")), \
             patch('os.path.exists') as mock_exists:
            
            mock_exists.return_value = True
            
            with pytest.raises(ConfigError) as exc_info:
                load_config("/fake/config.yaml")
            
            assert "permission" in str(exc_info.value).lower()

    def test_load_config_io_error(self):
        """Test handling IO error."""
        with patch('builtins.open', side_effect=IOError("IO error")), \
             patch('os.path.exists') as mock_exists:
            
            mock_exists.return_value = True
            
            with pytest.raises(ConfigError):
                load_config("/fake/config.yaml")

    def test_load_config_unicode_content(self):
        """Test loading config with unicode content."""
        unicode_config = """default_engine: jina
output_dir: ./输出
llm:
  provider: openai
"""
        with patch('builtins.open', mock_open(read_data=unicode_config)), \
             patch('os.path.exists') as mock_exists:
            
            mock_exists.return_value = True
            
            config = load_config("/fake/config.yaml")
            
            assert config['output_dir'] == './输出'

    def test_load_config_with_null_values(self):
        """Test loading config with null values."""
        config_with_nulls = """default_engine: jina
openai_api_key: null
claude_api_key: ~
"""
        with patch('builtins.open', mock_open(read_data=config_with_nulls)), \
             patch('os.path.exists') as mock_exists:
            
            mock_exists.return_value = True
            
            config = load_config("/fake/config.yaml")
            
            # null values should be preserved or handled
            assert config['default_engine'] == 'jina'


# ============================================================================
# Deep Update Tests
# ============================================================================

class TestDeepUpdate:
    """Tests for deep dictionary update."""

    def test_deep_update_simple(self):
        """Test simple deep update."""
        base = {"a": 1, "b": 2}
        update = {"b": 3, "c": 4}
        
        _deep_update(base, update)
        
        assert base == {"a": 1, "b": 3, "c": 4}

    def test_deep_update_nested(self):
        """Test nested deep update."""
        base = {
            "llm": {
                "provider": "openai",
                "openai": {"model": "gpt-3"}
            }
        }
        update = {
            "llm": {
                "openai": {"model": "gpt-4"}
            }
        }
        
        _deep_update(base, update)
        
        assert base["llm"]["provider"] == "openai"  # Preserved
        assert base["llm"]["openai"]["model"] == "gpt-4"  # Updated

    def test_deep_update_adds_new_nested(self):
        """Test deep update adds new nested keys."""
        base = {"llm": {"provider": "openai"}}
        update = {"llm": {"claude": {"model": "claude-3"}}}
        
        _deep_update(base, update)
        
        assert base["llm"]["provider"] == "openai"
        assert base["llm"]["claude"]["model"] == "claude-3"

    def test_deep_update_empty_dict(self):
        """Test deep update with empty dict."""
        base = {"a": 1}
        update = {}
        
        _deep_update(base, update)
        
        assert base == {"a": 1}

    def test_deep_update_to_empty_base(self):
        """Test deep update to empty base."""
        base = {}
        update = {"a": 1, "b": {"c": 2}}
        
        _deep_update(base, update)
        
        assert base == {"a": 1, "b": {"c": 2}}

    def test_deep_update_overwrites_dict_with_value(self):
        """Test deep update overwrites dict with scalar value."""
        base = {"llm": {"provider": "openai"}}
        update = {"llm": "new_value"}
        
        _deep_update(base, update)
        
        assert base["llm"] == "new_value"


# ============================================================================
# Environment Variable Tests
# ============================================================================

class TestEnvironmentVariables:
    """Tests for environment variable handling."""

    def test_env_var_flat_mapping(self):
        """Test flat environment variable mapping."""
        config = {
            'jina_api_key': 'file-value',
            'openai_api_key': 'file-value'
        }
        
        env_vars = {
            'WEBCRAWLER_JINA_API_KEY': 'env-jina-key',
            'WEBCRAWLER_OPENAI_API_KEY': 'env-openai-key'
        }
        
        with patch.dict(os.environ, env_vars, clear=False):
            result = _merge_with_env(config)
            
            assert result['jina_api_key'] == 'env-jina-key'
            assert result['openai_api_key'] == 'env-openai-key'

    def test_env_var_nested_mapping(self):
        """Test nested environment variable mapping."""
        config = {
            'llm': {'openai': {'api_key': 'file-key'}},
            'crawler': {'default_engine': 'jina'}
        }
        
        env_vars = {
            'WEBCRAWLER_OPENAI_API_KEY': 'env-openai-key',
            'WEBCRAWLER_DEFAULT_ENGINE': 'puppeteer'
        }
        
        with patch.dict(os.environ, env_vars, clear=False):
            result = _merge_with_env(config)
            
            assert result['llm']['openai']['api_key'] == 'env-openai-key'
            assert result['crawler']['default_engine'] == 'puppeteer'

    def test_env_var_creates_nested_structure(self):
        """Test env var creates nested structure if missing."""
        config = {}
        
        env_vars = {
            'WEBCRAWLER_OPENAI_API_KEY': 'env-key'
        }
        
        with patch.dict(os.environ, env_vars, clear=False):
            result = _merge_with_env(config)
            
            assert result['llm']['openai']['api_key'] == 'env-key'

    def test_env_var_override_priority(self):
        """Test environment variables override file values."""
        config = {
            'jina_api_key': 'from-file',
            'only_in_file': 'value'
        }
        
        env_vars = {
            'WEBCRAWLER_JINA_API_KEY': 'from-env'
        }
        
        with patch.dict(os.environ, env_vars, clear=False):
            result = _merge_with_env(config)
            
            assert result['jina_api_key'] == 'from-env'
            assert result['only_in_file'] == 'value'

    def test_env_var_not_set_preserves_file_value(self):
        """Test when env var not set, file value preserved."""
        config = {
            'jina_api_key': 'file-key'
        }
        
        with patch.dict(os.environ, {}, clear=True):
            result = _merge_with_env(config)
            
            assert result['jina_api_key'] == 'file-key'

    def test_env_var_empty_string_overrides(self):
        """Test empty string env var overrides file value."""
        config = {
            'jina_api_key': 'file-key'
        }
        
        env_vars = {
            'WEBCRAWLER_JINA_API_KEY': ''
        }
        
        with patch.dict(os.environ, env_vars, clear=False):
            result = _merge_with_env(config)
            
            # Empty string is still a value
            assert result['jina_api_key'] == ''

    def test_all_env_vars_processed(self):
        """Test all defined env vars are processed."""
        config = {}
        
        env_vars = {
            'WEBCRAWLER_JINA_API_KEY': 'jina-key',
            'WEBCRAWLER_OPENAI_API_KEY': 'openai-key',
            'WEBCRAWLER_CLAUDE_API_KEY': 'claude-key',
            'WEBCRAWLER_DEFAULT_ENGINE': 'auto',
            'WEBCRAWLER_DEFAULT_PROVIDER': 'claude',
            'WEBCRAWLER_OUTPUT_DIR': '/custom/output'
        }
        
        with patch.dict(os.environ, env_vars, clear=False):
            result = _merge_with_env(config)
            
            assert result['jina_api_key'] == 'jina-key'
            assert result['openai_api_key'] == 'openai-key'
            assert result['claude_api_key'] == 'claude-key'
            assert result['default_engine'] == 'auto'
            assert result['default_provider'] == 'claude'
            assert result['output_dir'] == '/custom/output'


# ============================================================================
# Config Validation Tests
# ============================================================================

class TestConfigValidation:
    """Tests for config validation edge cases."""

    def test_valid_config_passes(self):
        """Test valid config passes validation."""
        config = {
            'crawler': {'default_engine': 'jina'},
            'llm': {'provider': 'openai'},
            'default_summary_level': 'medium'
        }
        
        # Should not raise
        validate_config(config)

    def test_invalid_engine_raises_error(self):
        """Test invalid engine raises ConfigError."""
        config = {
            'crawler': {'default_engine': 'invalid_engine'},
            'llm': {'provider': 'openai'}
        }
        
        with pytest.raises(ConfigError) as exc_info:
            validate_config(config)
        
        assert "engine" in str(exc_info.value).lower()

    def test_invalid_provider_raises_error(self):
        """Test invalid provider raises ConfigError."""
        config = {
            'crawler': {'default_engine': 'jina'},
            'llm': {'provider': 'invalid_provider'}
        }
        
        with pytest.raises(ConfigError) as exc_info:
            validate_config(config)
        
        assert "provider" in str(exc_info.value).lower()

    def test_invalid_summary_level_raises_error(self):
        """Test invalid summary level raises ConfigError."""
        config = {
            'crawler': {'default_engine': 'jina'},
            'llm': {'provider': 'openai'},
            'default_summary_level': 'invalid'
        }
        
        with pytest.raises(ConfigError) as exc_info:
            validate_config(config)
        
        assert "summary" in str(exc_info.value).lower() or "level" in str(exc_info.value).lower()

    def test_negative_timeout_raises_error(self):
        """Test negative timeout raises ConfigError."""
        config = {
            'crawler': {'default_engine': 'jina', 'jina_timeout': -1},
            'llm': {'provider': 'openai'}
        }
        
        with pytest.raises(ConfigError) as exc_info:
            validate_config(config)
        
        assert "timeout" in str(exc_info.value).lower() or "negative" in str(exc_info.value).lower()

    def test_auto_fallback_not_boolean_raises_error(self):
        """Test auto_fallback not boolean raises ConfigError."""
        config = {
            'crawler': {'default_engine': 'jina', 'auto_fallback': 'yes'},
            'llm': {'provider': 'openai'}
        }
        
        with pytest.raises(ConfigError) as exc_info:
            validate_config(config)
        
        assert "boolean" in str(exc_info.value).lower() or "type" in str(exc_info.value).lower()

    def test_zero_timeout_allowed(self):
        """Test zero timeout is allowed."""
        config = {
            'crawler': {'default_engine': 'jina', 'jina_timeout': 0},
            'llm': {'provider': 'openai'}
        }
        
        # Should not raise (0 is valid)
        validate_config(config)

    def test_all_valid_engines(self):
        """Test all valid engine values pass."""
        for engine in ['auto', 'jina', 'puppeteer']:
            config = {
                'crawler': {'default_engine': engine},
                'llm': {'provider': 'openai'}
            }
            # Should not raise
            validate_config(config)

    def test_all_valid_providers(self):
        """Test all valid provider values pass."""
        for provider in ['openai', 'claude']:
            config = {
                'crawler': {'default_engine': 'jina'},
                'llm': {'provider': provider}
            }
            # Should not raise
            validate_config(config)

    def test_all_valid_summary_levels(self):
        """Test all valid summary level values pass."""
        for level in ['raw', 'brief', 'medium', 'detailed']:
            config = {
                'crawler': {'default_engine': 'jina'},
                'llm': {'provider': 'openai'},
                'default_summary_level': level
            }
            # Should not raise
            validate_config(config)


# ============================================================================
# Create Default Config Tests
# ============================================================================

class TestCreateDefaultConfig:
    """Tests for default config creation."""

    def test_create_default_config_returns_dict(self):
        """Test create_default_config returns dictionary."""
        with patch('os.makedirs'), \
             patch('builtins.open', mock_open()), \
             patch('os.path.dirname'):
            
            config = create_default_config("/fake/config.yaml")
            
            assert isinstance(config, dict)
            assert 'default_engine' in config

    def test_create_default_config_creates_directory(self):
        """Test create_default_config creates directory."""
        with patch('os.makedirs') as mock_makedirs, \
             patch('builtins.open', mock_open()), \
             patch('os.path.dirname') as mock_dirname:
            
            mock_dirname.return_value = "/fake/config/dir"
            
            create_default_config("/fake/config/dir/config.yaml")
            
            mock_makedirs.assert_called_once_with("/fake/config/dir", exist_ok=True)

    def test_create_default_config_writes_yaml(self):
        """Test create_default_config writes YAML for .yaml extension."""
        with patch('os.makedirs'), \
             patch('builtins.open', mock_open()) as mock_file, \
             patch('os.path.dirname'), \
             patch('yaml.dump') as mock_yaml_dump:
            
            create_default_config("/fake/config.yaml")
            
            mock_yaml_dump.assert_called_once()

    def test_create_default_config_writes_json(self):
        """Test create_default_config writes JSON for .json extension."""
        with patch('os.makedirs'), \
             patch('builtins.open', mock_open()) as mock_file, \
             patch('os.path.dirname'), \
             patch('json.dumps') as mock_json_dumps:
            
            create_default_config("/fake/config.json")
            
            mock_json_dumps.assert_called_once()

    def test_create_default_config_handles_makedirs_error(self):
        """Test create_default_config handles makedirs error gracefully."""
        with patch('os.makedirs', side_effect=OSError("Permission denied")), \
             patch('os.path.dirname'):
            
            # Should return defaults even if directory creation fails
            config = create_default_config("/fake/config.yaml")
            
            assert config is not None
            assert 'default_engine' in config

    def test_create_default_config_handles_write_error(self):
        """Test create_default_config handles write error gracefully."""
        with patch('os.makedirs'), \
             patch('builtins.open', side_effect=IOError("Write failed")), \
             patch('os.path.dirname'):
            
            # Should return defaults even if write fails
            config = create_default_config("/fake/config.yaml")
            
            assert config is not None
            assert 'default_engine' in config


# ============================================================================
# Update Config Tests
# ============================================================================

class TestUpdateConfig:
    """Tests for config update functionality."""

    def test_update_simple_key(self):
        """Test updating simple key."""
        with patch('agent_crawler.config.load_config') as mock_load, \
             patch('builtins.open', mock_open()), \
             patch('yaml.dump') as mock_yaml_dump:
            
            mock_load.return_value = {'default_engine': 'jina'}
            
            update_config('default_engine', 'puppeteer', '/fake/config.yaml')
            
            call_args = mock_yaml_dump.call_args
            config_arg = call_args[0][0] if call_args[0] else call_args[1].get('data')
            if config_arg:
                assert config_arg['default_engine'] == 'puppeteer'

    def test_update_nested_key(self):
        """Test updating nested key with dot notation."""
        with patch('agent_crawler.config.load_config') as mock_load, \
             patch('builtins.open', mock_open()), \
             patch('yaml.dump') as mock_yaml_dump:
            
            mock_load.return_value = {'llm': {'provider': 'openai'}}
            
            update_config('llm.provider', 'claude', '/fake/config.yaml')
            
            call_args = mock_yaml_dump.call_args
            config_arg = call_args[0][0] if call_args[0] else call_args[1].get('data')
            if config_arg:
                assert config_arg['llm']['provider'] == 'claude'

    def test_update_creates_nested_structure(self):
        """Test update creates nested structure if missing."""
        with patch('agent_crawler.config.load_config') as mock_load, \
             patch('builtins.open', mock_open()), \
             patch('yaml.dump') as mock_yaml_dump:
            
            mock_load.return_value = {}
            
            update_config('llm.openai.api_key', 'new-key', '/fake/config.yaml')
            
            call_args = mock_yaml_dump.call_args
            config_arg = call_args[0][0] if call_args[0] else call_args[1].get('data')
            if config_arg:
                assert config_arg['llm']['openai']['api_key'] == 'new-key'

    def test_update_parses_boolean_true(self):
        """Test update parses 'true' as boolean."""
        with patch('agent_crawler.config.load_config') as mock_load, \
             patch('builtins.open', mock_open()), \
             patch('yaml.dump') as mock_yaml_dump:
            
            mock_load.return_value = {'auto_fallback': False}
            
            update_config('auto_fallback', 'true', '/fake/config.yaml')
            
            call_args = mock_yaml_dump.call_args
            config_arg = call_args[0][0] if call_args[0] else call_args[1].get('data')
            if config_arg:
                assert config_arg['auto_fallback'] is True

    def test_update_parses_boolean_false(self):
        """Test update parses 'false' as boolean."""
        with patch('agent_crawler.config.load_config') as mock_load, \
             patch('builtins.open', mock_open()), \
             patch('yaml.dump') as mock_yaml_dump:
            
            mock_load.return_value = {'auto_fallback': True}
            
            update_config('auto_fallback', 'false', '/fake/config.yaml')
            
            call_args = mock_yaml_dump.call_args
            config_arg = call_args[0][0] if call_args[0] else call_args[1].get('data')
            if config_arg:
                assert config_arg['auto_fallback'] is False

    def test_update_parses_integer(self):
        """Test update parses numeric string as integer."""
        with patch('agent_crawler.config.load_config') as mock_load, \
             patch('builtins.open', mock_open()), \
             patch('yaml.dump') as mock_yaml_dump:
            
            mock_load.return_value = {'request_timeout': 30}
            
            update_config('request_timeout', '60', '/fake/config.yaml')
            
            call_args = mock_yaml_dump.call_args
            config_arg = call_args[0][0] if call_args[0] else call_args[1].get('data')
            if config_arg:
                assert config_arg['request_timeout'] == 60
                assert isinstance(config_arg['request_timeout'], int)

    def test_update_keeps_string_for_non_numeric(self):
        """Test update keeps value as string if not numeric."""
        with patch('agent_crawler.config.load_config') as mock_load, \
             patch('builtins.open', mock_open()), \
             patch('yaml.dump') as mock_yaml_dump:
            
            mock_load.return_value = {'default_engine': 'jina'}
            
            update_config('default_engine', 'puppeteer', '/fake/config.yaml')
            
            call_args = mock_yaml_dump.call_args
            config_arg = call_args[0][0] if call_args[0] else call_args[1].get('data')
            if config_arg:
                assert config_arg['default_engine'] == 'puppeteer'
                assert isinstance(config_arg['default_engine'], str)


# ============================================================================
# Config Path Tests
# ============================================================================

class TestConfigPath:
    """Tests for config path resolution."""

    def test_get_config_path_from_env(self):
        """Test get_config_path returns env var value."""
        with patch.dict(os.environ, {'WEBCRAWLER_CONFIG': '/custom/config.yaml'}):
            path = get_config_path()
            assert path == '/custom/config.yaml'

    def test_get_config_path_default(self):
        """Test get_config_path returns default when env not set."""
        with patch.dict(os.environ, {}, clear=True):
            path = get_config_path()
            assert '.agent_crawler' in path
            assert 'config.yaml' in path

    def test_load_config_with_none_path(self):
        """Test load_config with None path uses default."""
        with patch('agent_crawler.config.get_config_path') as mock_get_path, \
             patch('os.path.exists') as mock_exists, \
             patch('agent_crawler.config.create_default_config') as mock_create:
            
            mock_get_path.return_value = '/default/config.yaml'
            mock_exists.return_value = False
            mock_create.return_value = DEFAULT_CONFIG.copy()
            
            load_config(None)
            
            mock_get_path.assert_called_once()
