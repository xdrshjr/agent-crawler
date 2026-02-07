"""
Tests for CLI commands.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from typer.testing import CliRunner
import os


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def cli_runner():
    """Create a Typer CLI test runner."""
    return CliRunner()


@pytest.fixture
def sample_url():
    """Sample URL for testing."""
    return "https://example.com/article"


@pytest.fixture
def mock_config():
    """Mock configuration."""
    return {
        "default_engine": "jina",
        "jina_api_key": "test-jina-key",
        "openai_api_key": "test-openai-key",
        "claude_api_key": "test-claude-key",
        "default_provider": "openai",
        "default_summary_level": "medium",
        "output_dir": "./summaries",
        "auto_fallback": True
    }


@pytest.fixture
def mock_content():
    """Mock Content object for testing."""
    from datetime import datetime
    from agent_crawler.crawler.base import Content
    
    return Content(
        url="https://example.com/article",
        title="Test Article",
        content="Article content for testing.",
        engine_used="jina",
        word_count=100,
        timestamp=datetime.now(),
        success=True,
        error_message=None
    )


# ============================================================================
# Main CLI Tests
# ============================================================================

def test_cli_no_args(cli_runner):
    """Test CLI with no arguments shows help."""
    from agent_crawler.cli import app
    
    result = cli_runner.invoke(app)
    
    # With no_args_is_help=True, this should show help and exit 0
    assert result.exit_code == 0 or "Usage:" in result.output


def test_cli_help(cli_runner):
    """Test CLI help command."""
    from agent_crawler.cli import app
    
    result = cli_runner.invoke(app, ['--help'])
    
    assert result.exit_code == 0
    assert "Web crawler" in result.output or "crawl" in result.output.lower()


def test_cli_version(cli_runner):
    """Test CLI version flag."""
    from agent_crawler.cli import app, __version__
    
    result = cli_runner.invoke(app, ['crawl', '--version'])
    
    # Version might exit with code 0 or be in output
    assert __version__ in result.output or result.exit_code == 0


# ============================================================================
# Crawl Command Tests
# ============================================================================

def test_cli_crawl_success(cli_runner, sample_url, mock_config, mock_content):
    """Test successful crawl command."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
         patch('agent_crawler.cli.OutputWriter') as mock_writer_class:
        
        mock_load_config.return_value = mock_config
        
        mock_engine = MagicMock()
        mock_engine.fetch = AsyncMock(return_value=mock_content)
        mock_engine.__aenter__ = AsyncMock(return_value=mock_engine)
        mock_engine.__aexit__ = AsyncMock(return_value=False)
        mock_engine_class.return_value = mock_engine
        
        mock_writer = MagicMock()
        mock_writer.write = AsyncMock(return_value="/path/to/output.md")
        mock_writer_class.return_value = mock_writer
        
        result = cli_runner.invoke(app, ['crawl', sample_url])
        
        assert result.exit_code == 0


def test_cli_crawl_with_engine_option(cli_runner, sample_url, mock_config, mock_content):
    """Test crawl command with --engine option."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
        
        mock_load_config.return_value = mock_config
        
        mock_engine = MagicMock()
        mock_engine.fetch = AsyncMock(return_value=mock_content)
        mock_engine.__aenter__ = AsyncMock(return_value=mock_engine)
        mock_engine.__aexit__ = AsyncMock(return_value=False)
        mock_engine_class.return_value = mock_engine
        
        result = cli_runner.invoke(app, ['crawl', sample_url, '--engine', 'puppeteer'])
        
        assert result.exit_code == 0


def test_cli_crawl_invalid_url(cli_runner):
    """Test crawl command with invalid URL."""
    from agent_crawler.cli import app
    
    result = cli_runner.invoke(app, ['crawl', 'not-a-url'])
    
    # CLI should handle invalid URLs gracefully
    assert result.exit_code != 0 or "Error" in result.output or "invalid" in result.output.lower()


def test_cli_crawl_crawler_error(cli_runner, sample_url, mock_config):
    """Test crawl command when crawler fails."""
    from agent_crawler.cli import app
    from agent_crawler.crawler.base import CrawlerError
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
        
        mock_load_config.return_value = mock_config
        
        mock_engine = MagicMock()
        mock_engine.fetch = AsyncMock(side_effect=CrawlerError("Site blocked"))
        mock_engine_class.return_value = mock_engine
        
        result = cli_runner.invoke(app, ['crawl', sample_url])
        
        assert result.exit_code != 0


def test_cli_crawl_output_option(cli_runner, sample_url, mock_config, mock_content):
    """Test crawl command with --output-dir option."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
         patch('agent_crawler.cli.OutputWriter') as mock_writer_class:
        
        mock_load_config.return_value = mock_config
        
        mock_engine = MagicMock()
        mock_engine.fetch = AsyncMock(return_value=mock_content)
        mock_engine_class.return_value = mock_engine
        
        mock_writer = MagicMock()
        mock_writer.write = AsyncMock(return_value="/custom/path.md")
        mock_writer_class.return_value = mock_writer
        
        result = cli_runner.invoke(app, [
            'crawl', sample_url,
            '--output-dir', '/custom/path'
        ])
        
        assert result.exit_code == 0


# ============================================================================
# Summarize Command Tests
# ============================================================================

def test_cli_summarize_success(cli_runner, mock_config, mock_content):
    """Test successful summarize command with file input."""
    from agent_crawler.cli import cli
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('builtins.open', patch_open := MagicMock()), \
         patch('agent_crawler.cli.Summarizer') as mock_summarizer_class, \
         patch('agent_crawler.cli.OutputWriter') as mock_writer_class:
        
        mock_load_config.return_value = mock_config
        
        # Mock file reading
        mock_file = MagicMock()
        mock_file.read.return_value = "Article content to summarize"
        mock_file.__enter__ = MagicMock(return_value=mock_file)
        mock_file.__exit__ = MagicMock(return_value=False)
        patch_open.return_value = mock_file
        
        mock_summarizer = MagicMock()
        mock_summarizer.summarize = AsyncMock(return_value="Summarized content")
        mock_summarizer_class.return_value = mock_summarizer
        
        mock_writer = MagicMock()
        mock_writer.write = AsyncMock(return_value="/path/to/summary.md")
        mock_writer_class.return_value = mock_writer
        
        result = cli_runner.invoke(cli, ['crawl', 'https://example.com/article.txt'])
        
        assert result.exit_code == 0


def test_cli_summarize_with_level(cli_runner, mock_config, mock_content):
    """Test crawl command with --summary level option."""
    from agent_crawler.cli import cli
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
         patch('agent_crawler.cli.Summarizer') as mock_summarizer_class:
        
        mock_load_config.return_value = mock_config
        
        mock_engine = MagicMock()
        mock_engine.fetch = AsyncMock(return_value=mock_content)
        mock_engine_class.return_value = mock_engine
        
        mock_summarizer = MagicMock()
        mock_summarizer.summarize = AsyncMock(return_value="Brief summary")
        mock_summarizer_class.return_value = mock_summarizer
        
        result = cli_runner.invoke(cli, [
            'crawl', 'https://example.com',
            '--summary', 'brief'
        ])
        
        assert result.exit_code == 0


def test_cli_summarize_with_provider(cli_runner, mock_config, mock_content):
    """Test crawl command with --provider option."""
    from agent_crawler.cli import cli
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
         patch('agent_crawler.cli.Summarizer') as mock_summarizer_class:
        
        mock_load_config.return_value = mock_config
        
        mock_engine = MagicMock()
        mock_engine.fetch = AsyncMock(return_value=mock_content)
        mock_engine_class.return_value = mock_engine
        
        mock_summarizer = MagicMock()
        mock_summarizer.summarize = AsyncMock(return_value="Summary")
        mock_summarizer_class.return_value = mock_summarizer
        
        result = cli_runner.invoke(cli, [
            'crawl', 'https://example.com',
            '--provider', 'claude'
        ])
        
        assert result.exit_code == 0


# ============================================================================
# Config Command Tests
# ============================================================================

def test_cli_config_show(cli_runner, mock_config):
    """Test config show command."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.load_config') as mock_load_config:
        mock_load_config.return_value = mock_config
        
        result = cli_runner.invoke(app, ['config', 'show'])
        
        assert result.exit_code == 0


def test_cli_config_init(cli_runner):
    """Test config init command."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.create_default_config') as mock_create, \
         patch('os.path.exists') as mock_exists:
        
        mock_exists.return_value = False
        mock_create.return_value = "/home/user/.agent_crawler/config.yaml"
        
        result = cli_runner.invoke(app, ['config', 'init'])
        
        assert result.exit_code == 0
        assert "created" in result.output.lower() or "initialized" in result.output.lower()


def test_cli_config_init_already_exists(cli_runner):
    """Test config init when config already exists."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('os.path.exists') as mock_exists:
        
        mock_exists.return_value = True
        mock_load_config.return_value = {}
        
        result = cli_runner.invoke(app, ['config', 'init'])
        
        # Should either succeed or show already exists message
        assert result.exit_code == 0 or "already exists" in result.output.lower()


def test_cli_config_set(cli_runner):
    """Test config set command."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.config.update_config') as mock_update:
        mock_update.return_value = None
        
        result = cli_runner.invoke(app, [
            'config', 'set',
            'default_engine', 'puppeteer'
        ])
        
        assert result.exit_code == 0


def test_cli_config_get(cli_runner, mock_config):
    """Test config get command."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.load_config') as mock_load_config:
        mock_load_config.return_value = mock_config
        
        result = cli_runner.invoke(app, ['config', 'get', 'default_engine'])
        
        assert result.exit_code == 0


# ============================================================================
# Batch Command Tests (Crawl with multiple URLs)
# ============================================================================

def test_cli_batch_crawl(cli_runner, mock_config, mock_content):
    """Test batch processing via multiple crawl commands."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
        
        mock_load_config.return_value = mock_config
        
        mock_engine = MagicMock()
        mock_engine.fetch = AsyncMock(return_value=mock_content)
        mock_engine_class.return_value = mock_engine
        
        # Test crawling multiple URLs (simulated batch)
        urls = [
            'https://example.com/1',
            'https://example.com/2'
        ]
        
        for url in urls:
            result = cli_runner.invoke(app, ['crawl', url])
            assert result.exit_code == 0
        
        assert mock_engine.fetch.call_count == 2


def test_cli_batch_with_summary(cli_runner, mock_config, mock_content):
    """Test batch crawl with summarization."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
         patch('agent_crawler.cli.Summarizer') as mock_summarizer_class:
        
        mock_load_config.return_value = mock_config
        
        mock_engine = MagicMock()
        mock_engine.fetch = AsyncMock(return_value=mock_content)
        mock_engine_class.return_value = mock_engine
        
        mock_summarizer = MagicMock()
        mock_summarizer.summarize = AsyncMock(return_value="Summary")
        mock_summarizer_class.return_value = mock_summarizer
        
        result = cli_runner.invoke(app, [
            'crawl', 'https://example.com',
            '--summary', 'brief'
        ])
        
        assert result.exit_code == 0


# ============================================================================
# Error Handling Tests
# ============================================================================

def test_cli_keyboard_interrupt(cli_runner, sample_url):
    """Test CLI handles keyboard interrupt gracefully."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.load_config') as mock_load_config:
        mock_load_config.side_effect = KeyboardInterrupt()
        
        result = cli_runner.invoke(app, ['crawl', sample_url])
        
        assert result.exit_code != 0


def test_cli_unexpected_error(cli_runner, sample_url):
    """Test CLI handles unexpected errors gracefully."""
    from agent_crawler.cli import app
    
    with patch('agent_crawler.cli.load_config') as mock_load_config:
        mock_load_config.side_effect = Exception("Unexpected error")
        
        result = cli_runner.invoke(app, ['crawl', sample_url])
        
        assert result.exit_code != 0


def test_cli_missing_api_key(cli_runner, sample_url, mock_config):
    """Test CLI behavior when API key is missing."""
    from agent_crawler.cli import app
    
    config_no_key = mock_config.copy()
    config_no_key['openai_api_key'] = None
    
    with patch('agent_crawler.cli.load_config') as mock_load_config, \
         patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class:
        
        mock_load_config.return_value = config_no_key
        
        mock_engine = MagicMock()
        mock_engine.fetch = AsyncMock(return_value=MagicMock(
            url=sample_url,
            title="Test",
            content="Content",
            engine_used="jina",
            word_count=100,
            success=True
        ))
        mock_engine_class.return_value = mock_engine
        
        # Should still work but may show warning about API key
        result = cli_runner.invoke(app, [
            'crawl', sample_url,
            '--summary', 'raw'  # Use raw to avoid needing API key
        ])
        
        assert result.exit_code == 0


# ============================================================================
# Summary Level Tests (All 4 levels)
# ============================================================================

def test_cli_all_summary_levels(cli_runner, sample_url, mock_config, mock_content):
    """Test CLI with all 4 summary levels."""
    from agent_crawler.cli import app
    
    levels = ['raw', 'brief', 'medium', 'detailed']
    
    for level in levels:
        with patch('agent_crawler.cli.load_config') as mock_load_config, \
             patch('agent_crawler.cli.CrawlerEngine') as mock_engine_class, \
             patch('agent_crawler.cli.Summarizer') as mock_summarizer_class:
            
            mock_load_config.return_value = mock_config
            
            mock_engine = MagicMock()
            mock_engine.fetch = AsyncMock(return_value=mock_content)
            mock_engine_class.return_value = mock_engine
            
            mock_summarizer = MagicMock()
            mock_summarizer.summarize = AsyncMock(return_value=f"{level} summary")
            mock_summarizer_class.return_value = mock_summarizer
            
            result = cli_runner.invoke(app, [
                'crawl', sample_url,
                '--summary', level
            ])
            
            assert result.exit_code == 0, f"Failed for level: {level}"
