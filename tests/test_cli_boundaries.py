"""
Tests for CLI boundary cases and edge conditions.

QA Engineer 2 - Testing focus:
1. CLI parameter boundary cases
2. Invalid input handling
3. Edge cases in argument parsing
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock, mock_open
import os

from agent_crawler.crawler.base import CrawlerError


# ============================================================================
# URL Boundary Tests
# ============================================================================

class TestCliUrlBoundaries:
    """Tests for URL parameter boundary cases."""

    @pytest.fixture
    def cli_runner(self):
        """Create a Typer CLI test runner."""
        from typer.testing import CliRunner
        return CliRunner()

    def test_url_without_scheme(self, cli_runner):
        """Test URL without scheme gets https:// prepended."""
        from agent_crawler.cli import app
        
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
             patch('agent_crawler.cli.OutputWriter') as mock_writer_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            mock_writer = MagicMock()
            mock_writer.write = AsyncMock(return_value="/path/to/output.md")
            mock_writer_class.return_value = mock_writer
            
            # URL without scheme
            result = cli_runner.invoke(app, ['crawl', 'example.com'])
            
            # Should succeed (URL gets https:// prepended)
            assert result.exit_code == 0

    def test_url_with_http_scheme(self, cli_runner):
        """Test URL with http:// scheme."""
        from agent_crawler.cli import app
        
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="http://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, ['crawl', 'http://example.com', '--summary', 'raw'])
            assert result.exit_code == 0

    def test_url_with_https_scheme(self, cli_runner):
        """Test URL with https:// scheme."""
        from agent_crawler.cli import app
        
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, ['crawl', 'https://example.com', '--summary', 'raw'])
            assert result.exit_code == 0

    def test_url_with_path(self, cli_runner):
        """Test URL with path component."""
        from agent_crawler.cli import app
        
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com/path/to/page",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com/path/to/page',
                '--summary', 'raw'
            ])
            assert result.exit_code == 0

    def test_url_with_query_params(self, cli_runner):
        """Test URL with query parameters."""
        from agent_crawler.cli import app
        
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com?page=1&sort=desc",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com?page=1&sort=desc',
                '--summary', 'raw'
            ])
            assert result.exit_code == 0

    def test_url_with_fragment(self, cli_runner):
        """Test URL with fragment."""
        from agent_crawler.cli import app
        
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com#section1",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com#section1',
                '--summary', 'raw'
            ])
            assert result.exit_code == 0

    def test_url_with_special_characters(self, cli_runner):
        """Test URL with special characters."""
        from agent_crawler.cli import app
        
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com/page-with-dashes_and_underscores",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com/page-with-dashes_and_underscores',
                '--summary', 'raw'
            ])
            assert result.exit_code == 0

    def test_invalid_url_format(self, cli_runner):
        """Test invalid URL format is rejected."""
        from agent_crawler.cli import app
        
        with patch('agent_crawler.cli.load_config') as mock_load_config:
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            result = cli_runner.invoke(app, ['crawl', 'not-a-valid-url'])
            
            assert result.exit_code == 1
            assert "Invalid URL" in result.output or "Error" in result.output

    def test_url_with_port(self, cli_runner):
        """Test URL with port number."""
        from agent_crawler.cli import app
        
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com:8080",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com:8080',
                '--summary', 'raw'
            ])
            assert result.exit_code == 0


# ============================================================================
# Summary Level Boundary Tests
# ============================================================================

class TestCliSummaryLevelBoundaries:
    """Tests for summary level parameter boundaries."""

    @pytest.mark.parametrize("level", ["raw", "brief", "medium", "detailed"])
    def test_all_valid_summary_levels(self, cli_runner, level):
        """Test all valid summary levels."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--summary', level
            ])
            
            assert result.exit_code == 0, f"Failed for level: {level}"

    def test_invalid_summary_level(self, cli_runner):
        """Test invalid summary level is rejected."""
        with patch('agent_crawler.cli.load_config') as mock_load_config:
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--summary', 'invalid_level'
            ])
            
            assert result.exit_code == 1
            assert "Invalid Summary Level" in result.output or "valid" in result.output.lower()

    def test_summary_level_case_sensitivity(self, cli_runner):
        """Test summary level case handling."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            # Test uppercase - typer should handle case_insensitive
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--summary', 'BRIEF'
            ])
            
            # Typer with case_sensitive=False should handle this
            assert result.exit_code == 0


# ============================================================================
# Engine Option Boundary Tests
# ============================================================================

class TestCliEngineBoundaries:
    """Tests for engine parameter boundaries."""

    @pytest.mark.parametrize("engine", ["auto", "jina", "puppeteer"])
    def test_all_valid_engines(self, cli_runner, engine):
        """Test all valid engine options."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used=engine,
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--engine', engine,
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 0, f"Failed for engine: {engine}"

    def test_invalid_engine(self, cli_runner):
        """Test invalid engine is handled."""
        # Note: Typer with Literal type should validate this
        # If invalid, it won't even reach our code
        with patch('agent_crawler.cli.load_config') as mock_load_config:
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--engine', 'invalid_engine',
                '--summary', 'raw'
            ])
            
            # Typer should catch invalid choice
            assert result.exit_code != 0 or "Invalid" in result.output or "Error" in result.output


# ============================================================================
# Provider Option Boundary Tests
# ============================================================================

class TestCliProviderBoundaries:
    """Tests for provider parameter boundaries."""

    @pytest.mark.parametrize("provider", ["openai", "claude"])
    def test_all_valid_providers(self, cli_runner, provider):
        """Test all valid provider options."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
             patch('agent_crawler.cli.Summarizer') as mock_summarizer_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {
                    'provider': provider,
                    provider: {'api_key': 'test-key', 'model': 'test-model'}
                }
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            mock_summarizer = MagicMock()
            mock_summarizer.summarize = AsyncMock(return_value="Summary")
            mock_summarizer_class.return_value = mock_summarizer
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--provider', provider,
                '--summary', 'brief'
            ])
            
            assert result.exit_code == 0, f"Failed for provider: {provider}"


# ============================================================================
# Output Directory Boundary Tests
# ============================================================================

class TestCliOutputDirBoundaries:
    """Tests for output directory parameter boundaries."""

    def test_relative_output_path(self, cli_runner):
        """Test relative output path."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
             patch('agent_crawler.cli.OutputWriter') as mock_writer_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            mock_writer = MagicMock()
            mock_writer.write = AsyncMock(return_value="./my-output/output.md")
            mock_writer_class.return_value = mock_writer
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--output-dir', './my-output',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 0

    def test_absolute_output_path(self, cli_runner):
        """Test absolute output path."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
             patch('agent_crawler.cli.OutputWriter') as mock_writer_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            mock_writer = MagicMock()
            mock_writer.write = AsyncMock(return_value="/home/user/output.md")
            mock_writer_class.return_value = mock_writer
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--output-dir', '/home/user/crawls',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 0

    def test_tilde_output_path(self, cli_runner):
        """Test output path with tilde expansion."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
             patch('agent_crawler.cli.OutputWriter') as mock_writer_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            mock_writer = MagicMock()
            mock_writer.write = AsyncMock(return_value="~/crawls/output.md")
            mock_writer_class.return_value = mock_writer
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--output-dir', '~/crawls',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 0


# ============================================================================
# Config Path Boundary Tests
# ============================================================================

class TestCliConfigPathBoundaries:
    """Tests for config path parameter boundaries."""

    def test_custom_config_path(self, cli_runner):
        """Test custom config file path."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--config', '/path/to/custom/config.yaml',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 0
            mock_load_config.assert_called_with('/path/to/custom/config.yaml')

    def test_relative_config_path(self, cli_runner):
        """Test relative config file path."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--config', './config.yaml',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 0


# ============================================================================
# Verbose Flag Tests
# ============================================================================

class TestCliVerboseFlag:
    """Tests for verbose flag behavior."""

    def test_verbose_true(self, cli_runner):
        """Test with --verbose flag."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--verbose',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 0

    def test_verbose_false(self, cli_runner):
        """Test without --verbose flag."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 0

    def test_verbose_short_flag(self, cli_runner):
        """Test with -v short flag."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '-v',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 0


# ============================================================================
# Multiple Options Tests
# ============================================================================

class TestCliMultipleOptions:
    """Tests for combining multiple CLI options."""

    def test_all_options_combined(self, cli_runner):
        """Test all options used together."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
             patch('agent_crawler.cli.Summarizer') as mock_summarizer_class, \
             patch('agent_crawler.cli.OutputWriter') as mock_writer_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {
                    'provider': 'openai',
                    'openai': {'api_key': 'test-key', 'model': 'gpt-4'}
                }
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="puppeteer",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            mock_summarizer = MagicMock()
            mock_summarizer.summarize = AsyncMock(return_value="Detailed summary")
            mock_summarizer_class.return_value = mock_summarizer
            
            mock_writer = MagicMock()
            mock_writer.write = AsyncMock(return_value="/output/path.md")
            mock_writer_class.return_value = mock_writer
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--engine', 'puppeteer',
                '--summary', 'detailed',
                '--provider', 'openai',
                '--output-dir', './custom-output',
                '--verbose'
            ])
            
            assert result.exit_code == 0

    def test_short_options_combined(self, cli_runner):
        """Test short options used together."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="Test",
                content="Content",
                engine_used="jina",
                word_count=100,
                success=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '-e', 'jina',
                '-s', 'raw',
                '-o', './output'
            ])
            
            assert result.exit_code == 0


# ============================================================================
# Error Handling Boundary Tests
# ============================================================================

class TestCliErrorBoundaries:
    """Tests for CLI error handling edge cases."""

    def test_crawler_blocked_error(self, cli_runner):
        """Test handling of crawler blocked error."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(side_effect=CrawlerError(
                "Access blocked (403)",
                is_blocked=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 1
            assert "Error" in result.output or "blocked" in result.output.lower()

    def test_crawler_rate_limit_error(self, cli_runner):
        """Test handling of crawler rate limit error."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(side_effect=CrawlerError(
                "Rate limited (429)",
                is_blocked=True,
                retry_after=120
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 1

    def test_crawler_timeout_error(self, cli_runner):
        """Test handling of crawler timeout error."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(side_effect=CrawlerError(
                "Request timeout",
                is_retryable=True
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 1

    def test_empty_content_result(self, cli_runner):
        """Test handling when crawler returns empty content."""
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
            
            mock_load_config.return_value = {
                'default_engine': 'jina',
                'output_dir': './output',
                'llm': {'provider': 'openai', 'openai': {'api_key': ''}}
            }
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=MagicMock(
                url="https://example.com",
                title="",
                content="",
                engine_used="jina",
                word_count=0,
                success=False,
                error_message="Empty content"
            ))
            mock_engine_class.return_value = mock_engine
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--summary', 'raw'
            ])
            
            # Should fail due to empty content
            assert result.exit_code == 1

    def test_config_error_handling(self, cli_runner):
        """Test handling of configuration error."""
        from agent_crawler.config import ConfigError
        
        with patch('agent_crawler.cli.load_config') as mock_load_config:
            mock_load_config.side_effect = ConfigError("Invalid config file")
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 1
            assert "Configuration Error" in result.output or "Error" in result.output

    def test_unexpected_error_handling(self, cli_runner):
        """Test handling of unexpected error."""
        with patch('agent_crawler.cli.load_config') as mock_load_config:
            mock_load_config.side_effect = RuntimeError("Unexpected error")
            
            result = cli_runner.invoke(app, [
                'crawl', 'https://example.com',
                '--summary', 'raw'
            ])
            
            assert result.exit_code == 1


# ============================================================================
# No Args Tests
# ============================================================================

class TestCliNoArgs:
    """Tests for CLI with no arguments."""

    def test_no_args_shows_help(self, cli_runner):
        """Test no arguments shows help."""
        result = cli_runner.invoke(app)
        
        assert result.exit_code == 0
        assert "Usage:" in result.output or "crawl" in result.output.lower()

    def test_help_flag(self, cli_runner):
        """Test --help flag."""
        result = cli_runner.invoke(app, ['--help'])
        
        assert result.exit_code == 0
        assert "Usage:" in result.output

    def test_crawl_help(self, cli_runner):
        """Test crawl --help."""
        result = cli_runner.invoke(app, ['crawl', '--help'])
        
        assert result.exit_code == 0
        assert "URL" in result.output or "Arguments:" in result.output
