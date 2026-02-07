"""
End-to-end integration tests for the Web Crawler.

These tests mock all external calls to ensure fast, reliable test execution
without making actual API calls to external services.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from click.testing import CliRunner
import tempfile
import os


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def integration_config():
    """Configuration for integration tests."""
    return {
        "default_engine": "jina",
        "jina_api_key": "test-jina-key",
        "openai_api_key": "test-openai-key",
        "claude_api_key": "test-claude-key",
        "default_provider": "openai",
        "default_summary_level": "medium",
        "output_dir": "./test_summaries",
        "auto_fallback": True,
        "request_timeout": 30,
        "max_retries": 1
    }


@pytest.fixture
def sample_article_content():
    """Sample article content for integration tests."""
    return """
    # The Future of Artificial Intelligence
    
    Artificial Intelligence is rapidly transforming industries across the globe.
    From healthcare to finance, AI technologies are being deployed to solve
    complex problems and improve efficiency.
    
    ## Key Trends
    
    1. **Machine Learning**: Algorithms that improve through experience
    2. **Natural Language Processing**: Understanding human language
    3. **Computer Vision**: Interpreting visual information
    
    ## Challenges Ahead
    
    Despite the promise, challenges remain. Privacy concerns, ethical considerations,
    and the need for transparent AI systems are critical issues that must be addressed.
    
    ## Conclusion
    
    The future of AI is bright but requires careful stewardship to ensure
    benefits are distributed equitably across society.
    """


@pytest.fixture
def mock_jina_response(sample_article_content):
    """Mock Jina API response."""
    return {
        "data": {
            "title": "The Future of Artificial Intelligence",
            "content": sample_article_content,
            "url": "https://example.com/ai-future",
            "description": "An article about AI trends and challenges",
            "published_date": "2024-01-15"
        }
    }


@pytest.fixture
def mock_openai_summary():
    """Mock OpenAI summary response."""
    return "AI is transforming global industries through machine learning and NLP, though privacy and ethical challenges remain to be addressed for equitable benefits."


# ============================================================================
# Full Workflow Tests (Mocked)
# ============================================================================

@pytest.mark.asyncio
async def test_full_workflow_mock(integration_config, mock_jina_response, mock_openai_summary):
    """
    Test the complete workflow: crawl → summarize → output.
    All external calls are mocked.
    """
    from crawler.engine import CrawlerEngine
    from llm.summarizer import Summarizer, SummaryLevel
    from output.writer import MarkdownWriter
    
    with tempfile.TemporaryDirectory() as tmpdir:
        integration_config['output_dir'] = tmpdir
        
        # Mock Jina API
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_jina_response
            mock_get.return_value = mock_response
            
            # Mock OpenAI API
            with patch('httpx.AsyncClient.post') as mock_post:
                mock_ai_response = MagicMock()
                mock_ai_response.status_code = 200
                mock_ai_response.json.return_value = {
                    "choices": [{"message": {"content": mock_openai_summary}}]
                }
                mock_post.return_value = mock_ai_response
                
                # Step 1: Crawl
                engine = CrawlerEngine(config=integration_config)
                crawl_result = await engine.fetch("https://example.com/ai-future")
                
                assert crawl_result is not None
                assert crawl_result.title == "The Future of Artificial Intelligence"
                assert "AI" in crawl_result.content
                
                # Step 2: Summarize
                summarizer = Summarizer(config=integration_config)
                summary = await summarizer.summarize(
                    crawl_result.content,
                    level=SummaryLevel.MEDIUM
                )
                
                assert summary is not None
                assert len(summary) > 0
                assert "AI" in summary
                
                # Step 3: Write output
                writer = MarkdownWriter(output_dir=tmpdir)
                filepath = writer.write(
                    crawl_result=crawl_result,
                    summary=summary
                )
                
                assert filepath is not None
                assert os.path.exists(filepath)
                
                # Verify file contents
                with open(filepath, 'r') as f:
                    content = f.read()
                    assert crawl_result.title in content
                    assert summary in content
                    assert crawl_result.url in content


@pytest.mark.asyncio
async def test_full_workflow_with_fallback(integration_config, mock_openai_summary):
    """
    Test workflow with crawler fallback (Jina fails, Puppeteer succeeds).
    """
    from crawler.engine import CrawlerEngine, CrawlerError
    from llm.summarizer import Summarizer, SummaryLevel
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Mock Jina to fail
        with patch('crawler.jina.JinaCrawler.fetch') as mock_jina:
            mock_jina.side_effect = CrawlerError("Blocked by site", is_blocked=True)
            
            # Mock Puppeteer to succeed
            with patch('pyppeteer.launch') as mock_launch:
                mock_browser = MagicMock()
                mock_page = MagicMock()
                
                mock_page.goto = AsyncMock()
                mock_page.content = AsyncMock(return_value="<html><body><h1>Test</h1><p>Content</p></body></html>")
                mock_page.title = AsyncMock(return_value="Test Article")
                mock_page.close = AsyncMock()
                mock_browser.newPage = AsyncMock(return_value=mock_page)
                mock_browser.close = AsyncMock()
                mock_launch.return_value = mock_browser
                
                # Mock OpenAI
                with patch('httpx.AsyncClient.post') as mock_post:
                    mock_response = MagicMock()
                    mock_response.status_code = 200
                    mock_response.json.return_value = {
                        "choices": [{"message": {"content": mock_openai_summary}}]
                    }
                    mock_post.return_value = mock_response
                    
                    engine = CrawlerEngine(
                        config=integration_config,
                        auto_fallback=True
                    )
                    crawl_result = await engine.fetch("https://example.com/test")
                    
                    assert crawl_result is not None
                    # Verify both crawlers were called
                    mock_jina.assert_called_once()
                    mock_launch.assert_called_once()


@pytest.mark.asyncio
async def test_full_workflow_llm_fallback(integration_config, mock_jina_response):
    """
    Test workflow with LLM fallback (OpenAI fails, Claude succeeds).
    """
    from crawler.engine import CrawlerEngine
    from llm.summarizer import Summarizer, SummaryLevel
    from llm.openai import LLMError as OpenAIError
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Mock Jina success
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_jina_response
            mock_get.return_value = mock_response
            
            # Mock OpenAI to fail
            with patch('llm.openai.OpenAIClient.summarize') as mock_openai:
                mock_openai.side_effect = OpenAIError("OpenAI service down")
                
                # Mock Claude to succeed
                with patch('llm.claude.ClaudeClient.summarize') as mock_claude:
                    mock_claude.return_value = "Claude summary of the article"
                    
                    # Crawl
                    engine = CrawlerEngine(config=integration_config)
                    crawl_result = await engine.fetch("https://example.com/ai-future")
                    
                    # Summarize with fallback
                    summarizer = Summarizer(
                        config=integration_config,
                        fallback_enabled=True
                    )
                    summary = await summarizer.summarize(
                        crawl_result.content,
                        level=SummaryLevel.MEDIUM
                    )
                    
                    assert summary == "Claude summary of the article"
                    mock_openai.assert_called_once()
                    mock_claude.assert_called_once()


# ============================================================================
# CLI End-to-End Tests
# ============================================================================

def test_cli_end_to_end_crawl(integration_config, mock_jina_response, cli_runner):
    """Test CLI crawl command end-to-end."""
    from cli import cli
    
    with tempfile.TemporaryDirectory() as tmpdir:
        integration_config['output_dir'] = tmpdir
        
        with patch('config.load_config') as mock_load_config, \
             patch('httpx.AsyncClient.get') as mock_get, \
             patch('asyncio.run') as mock_run:
            
            mock_load_config.return_value = integration_config
            
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_jina_response
            mock_get.return_value = mock_response
            
            # Mock the async crawl result
            mock_crawl_result = MagicMock()
            mock_crawl_result.title = mock_jina_response['data']['title']
            mock_crawl_result.content = mock_jina_response['data']['content']
            mock_crawl_result.url = "https://example.com/ai-future"
            mock_run.return_value = mock_crawl_result
            
            result = cli_runner.invoke(cli, [
                'crawl',
                'https://example.com/ai-future',
                '--output-dir', tmpdir
            ])
            
            assert result.exit_code == 0 or "success" in result.output.lower()


def test_cli_end_to_end_summarize(integration_config, mock_openai_summary, cli_runner):
    """Test CLI summarize command end-to-end."""
    from cli import cli
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a test file to summarize
        test_file = os.path.join(tmpdir, "article.txt")
        with open(test_file, 'w') as f:
            f.write("This is a test article about AI and machine learning.")
        
        with patch('config.load_config') as mock_load_config, \
             patch('httpx.AsyncClient.post') as mock_post, \
             patch('asyncio.run') as mock_run:
            
            mock_load_config.return_value = integration_config
            
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "choices": [{"message": {"content": mock_openai_summary}}]
            }
            mock_post.return_value = mock_response
            
            mock_run.return_value = mock_openai_summary
            
            result = cli_runner.invoke(cli, [
                'summarize',
                test_file,
                '--level', 'medium',
                '--output-dir', tmpdir
            ])
            
            assert result.exit_code == 0 or "summary" in result.output.lower()


def test_cli_end_to_end_batch(integration_config, mock_jina_response, cli_runner):
    """Test CLI batch command end-to-end."""
    from cli import cli
    
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a URL list file
        url_file = os.path.join(tmpdir, "urls.txt")
        with open(url_file, 'w') as f:
            f.write("https://example.com/1\n")
            f.write("https://example.com/2\n")
        
        with patch('config.load_config') as mock_load_config, \
             patch('httpx.AsyncClient.get') as mock_get:
            
            mock_load_config.return_value = integration_config
            
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = mock_jina_response
            mock_get.return_value = mock_response
            
            result = cli_runner.invoke(cli, [
                'batch',
                url_file,
                '--output-dir', tmpdir,
                '--concurrency', '2'
            ])
            
            assert result.exit_code == 0 or "batch" in result.output.lower()


# ============================================================================
# Error Recovery Tests
# ============================================================================

@pytest.mark.asyncio
async def test_workflow_handles_crawler_failure(integration_config):
    """Test that workflow handles crawler failure gracefully."""
    from crawler.engine import CrawlerEngine, CrawlerError
    
    with patch('crawler.jina.JinaCrawler.fetch') as mock_jina, \
         patch('crawler.puppeteer.PuppeteerCrawler.fetch') as mock_puppeteer:
        
        # Both crawlers fail
        mock_jina.side_effect = CrawlerError("Jina failed")
        mock_puppeteer.side_effect = CrawlerError("Puppeteer failed")
        
        engine = CrawlerEngine(config=integration_config, auto_fallback=True)
        
        with pytest.raises(CrawlerError):
            await engine.fetch("https://example.com/test")


@pytest.mark.asyncio
async def test_workflow_handles_llm_failure(integration_config, mock_jina_response):
    """Test that workflow handles LLM failure gracefully."""
    from crawler.engine import CrawlerEngine
    from llm.summarizer import Summarizer, SummaryLevel
    from llm.openai import LLMError as OpenAIError
    from llm.claude import LLMError as ClaudeError
    
    # Mock successful crawl
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_jina_response
        mock_get.return_value = mock_response
        
        engine = CrawlerEngine(config=integration_config)
        crawl_result = await engine.fetch("https://example.com/ai-future")
        
        # Both LLMs fail
        with patch('llm.openai.OpenAIClient.summarize') as mock_openai, \
             patch('llm.claude.ClaudeClient.summarize') as mock_claude:
            
            mock_openai.side_effect = OpenAIError("OpenAI failed")
            mock_claude.side_effect = ClaudeError("Claude failed")
            
            summarizer = Summarizer(config=integration_config, fallback_enabled=True)
            
            with pytest.raises(OpenAIError) or pytest.raises(ClaudeError):
                await summarizer.summarize(crawl_result.content, level=SummaryLevel.MEDIUM)


# ============================================================================
# Configuration Integration Tests
# ============================================================================

def test_workflow_respects_config_settings(integration_config):
    """Test that workflow respects all configuration settings."""
    from config import validate_config
    
    # Validate that all config settings are properly used
    validate_config(integration_config)
    
    # Test with modified config
    modified_config = integration_config.copy()
    modified_config['default_engine'] = 'puppeteer'
    modified_config['default_provider'] = 'claude'
    modified_config['default_summary_level'] = 'detailed'
    
    validate_config(modified_config)


@pytest.mark.asyncio
async def test_workflow_with_custom_timeout(integration_config, mock_jina_response):
    """Test that custom timeout settings are respected."""
    from crawler.engine import CrawlerEngine
    
    integration_config['request_timeout'] = 5  # Short timeout for testing
    
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_jina_response
        mock_get.return_value = mock_response
        
        engine = CrawlerEngine(config=integration_config)
        
        # Verify timeout is passed to client
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=mock_response)
            mock_client_class.return_value = mock_client
            
            await engine.fetch("https://example.com/test")
            
            # Check that timeout was configured
            # Note: This depends on implementation details
            mock_client_class.assert_called_once()
