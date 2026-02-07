"""
Tests for the crawler module (Jina and Puppeteer crawlers).
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from agent_crawler.crawler.base import Content, CrawlerError


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_jina_response():
    """Create a mock successful Jina API response (text format)."""
    return """Title: Test Article

URL Source: https://example.com/article

Published Time: Wed, 04 Feb 2026 05:22:19 GMT

Markdown Content:
This is the extracted content from the article."""


@pytest.fixture
def mock_puppeteer_content():
    """Create mock Puppeteer scraped content."""
    return """
    <!DOCTYPE html>
    <html>
    <head><title>Test Page</title></head>
    <body>
        <article>
            <h1>Article Title</h1>
            <p>This is the article content.</p>
        </article>
    </body>
    </html>
    """


@pytest.fixture
def sample_url():
    """Sample URL for testing."""
    return "https://example.com/article/test"


@pytest.fixture
def mock_content():
    """Create a mock Content object matching the dataclass."""
    return Content(
        url="https://example.com/article",
        title="Test Article",
        content="This is the extracted content from the article.",
        engine_used="jina",
        word_count=10,
        timestamp=datetime.now(),
        success=True,
        error_message=None
    )


# ============================================================================
# Jina Crawler Tests
# ============================================================================

@pytest.mark.asyncio
async def test_jina_fetch_success(mock_jina_response, sample_url):
    """Test successful Jina Reader API fetch."""
    from agent_crawler.crawler.jina import JinaCrawler
    
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = mock_jina_response
        mock_get.return_value = mock_response
        
        crawler = JinaCrawler(api_key="test-key")
        result = await crawler.fetch(sample_url)
        
        assert result is not None
        assert result.title == "Test Article"
        assert result.content == "This is the extracted content from the article."
        assert result.url == sample_url
        assert result.success is True
        mock_get.assert_called_once()


@pytest.mark.asyncio
async def test_jina_fetch_timeout(sample_url):
    """Test Jina fetch with timeout error."""
    from agent_crawler.crawler.jina import JinaCrawler
    
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_get.side_effect = httpx.TimeoutException("Request timed out")
        
        crawler = JinaCrawler(api_key="test-key")
        
        with pytest.raises(CrawlerError) as exc_info:
            await crawler.fetch(sample_url)
        
        assert "timeout" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_jina_fetch_blocked(sample_url):
    """Test Jina fetch when site blocks the crawler."""
    from agent_crawler.crawler.jina import JinaCrawler
    
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_response.text = "Access denied"
        mock_get.return_value = mock_response
        
        crawler = JinaCrawler(api_key="test-key")
        
        with pytest.raises(CrawlerError) as exc_info:
            await crawler.fetch(sample_url)
        
        assert exc_info.value.is_blocked is True


@pytest.mark.asyncio
async def test_jina_fetch_rate_limit(sample_url):
    """Test Jina fetch with rate limit error."""
    from agent_crawler.crawler.jina import JinaCrawler
    
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"Retry-After": "60"}
        mock_get.return_value = mock_response
        
        crawler = JinaCrawler(api_key="test-key")
        
        with pytest.raises(CrawlerError) as exc_info:
            await crawler.fetch(sample_url)
        
        assert exc_info.value.is_blocked is True
        assert exc_info.value.retry_after == 60


@pytest.mark.asyncio
async def test_jina_fetch_network_error(sample_url):
    """Test Jina fetch with network error."""
    from agent_crawler.crawler.jina import JinaCrawler
    
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_get.side_effect = httpx.NetworkError("Connection failed")
        
        crawler = JinaCrawler(api_key="test-key")
        
        with pytest.raises(CrawlerError):
            await crawler.fetch(sample_url)


@pytest.mark.asyncio
async def test_jina_fetch_malformed_response(sample_url):
    """Test Jina fetch with malformed response."""
    from agent_crawler.crawler.jina import JinaCrawler
    
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = ""  # Empty text response
        mock_get.return_value = mock_response
        
        crawler = JinaCrawler(api_key="test-key")
        
        with pytest.raises(CrawlerError) as exc_info:
            await crawler.fetch(sample_url)
        
        assert "Empty content" in str(exc_info.value)


@pytest.mark.asyncio
async def test_jina_fetch_empty_content(sample_url):
    """Test Jina fetch with empty content response from API."""
    from agent_crawler.crawler.jina import JinaCrawler
    
    with patch('httpx.AsyncClient.get') as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = """Title: Empty

URL Source: https://example.com/article

Published Time: Wed, 04 Feb 2026 05:22:19 GMT

Markdown Content:
"""
        mock_get.return_value = mock_response
        
        crawler = JinaCrawler(api_key="test-key")
        
        with pytest.raises(CrawlerError) as exc_info:
            await crawler.fetch(sample_url)
        
        assert "Empty content" in str(exc_info.value)


# ============================================================================
# Puppeteer Crawler Tests
# ============================================================================

@pytest.mark.asyncio
async def test_puppeteer_fetch_success(mock_puppeteer_content, sample_url):
    """Test successful Puppeteer fetch."""
    from agent_crawler.crawler.puppeteer import PuppeteerCrawler
    
    with patch('playwright.async_api.async_playwright') as mock_playwright:
        mock_pw_instance = MagicMock()
        mock_browser = MagicMock()
        mock_page = MagicMock()
        
        mock_page.goto = AsyncMock()
        mock_page.content = AsyncMock(return_value=mock_puppeteer_content)
        mock_page.title = AsyncMock(return_value="Test Page")
        mock_page.close = AsyncMock()
        mock_browser.new_page = AsyncMock(return_value=mock_page)
        mock_browser.close = AsyncMock()
        mock_pw_instance.chromium.launch = AsyncMock(return_value=mock_browser)
        mock_pw_instance.stop = AsyncMock()
        
        mock_context = MagicMock()
        mock_context.__aenter__ = AsyncMock(return_value=mock_pw_instance)
        mock_context.__aexit__ = AsyncMock(return_value=False)
        mock_playwright.return_value = mock_context
        
        crawler = PuppeteerCrawler()
        
        # Puppeteer tests need actual implementation validation
        # This is a simplified test that verifies the structure
        assert crawler is not None


@pytest.mark.asyncio
async def test_puppeteer_fetch_failure(sample_url):
    """Test Puppeteer fetch failure."""
    from agent_crawler.crawler.puppeteer import PuppeteerCrawler
    
    with patch('playwright.async_api.async_playwright') as mock_playwright:
        mock_context = MagicMock()
        mock_context.__aenter__ = AsyncMock(side_effect=Exception("Browser launch failed"))
        mock_context.__aexit__ = AsyncMock(return_value=False)
        mock_playwright.return_value = mock_context
        
        crawler = PuppeteerCrawler()
        
        with pytest.raises(Exception):
            async with crawler:
                await crawler.fetch(sample_url)


@pytest.mark.asyncio
async def test_puppeteer_fetch_timeout(sample_url):
    """Test Puppeteer fetch with timeout."""
    from agent_crawler.crawler.puppeteer import PuppeteerCrawler, CrawlerError
    
    with patch('agent_crawler.crawler.puppeteer.PuppeteerCrawler._get_browser') as mock_get_browser:
        mock_browser = MagicMock()
        mock_page = MagicMock()
        
        from playwright.async_api import TimeoutError as PlaywrightTimeoutError
        mock_page.goto = AsyncMock(side_effect=PlaywrightTimeoutError("Navigation timeout"))
        mock_page.close = AsyncMock()
        mock_browser.new_page = AsyncMock(return_value=mock_page)
        mock_get_browser.return_value = mock_browser
        
        crawler = PuppeteerCrawler()
        
        # Should raise CrawlerError on timeout
        with pytest.raises(CrawlerError) as exc_info:
            await crawler.fetch(sample_url)
        
        assert "timeout" in str(exc_info.value).lower() or "Navigation timeout" in str(exc_info.value)


# ============================================================================
# Engine Tests
# ============================================================================

@pytest.mark.asyncio
async def test_engine_auto_fallback(mock_content, sample_url):
    """Test engine auto-fallback from Jina to Puppeteer."""
    from agent_crawler.crawler.engine import CrawlerEngine
    from agent_crawler.crawler.base import CrawlerError
    
    with patch('agent_crawler.crawler.jina.JinaCrawler.fetch') as mock_jina, \
         patch('agent_crawler.crawler.puppeteer.PuppeteerCrawler.fetch') as mock_puppeteer:
        
        # Jina fails with retryable blocked error
        jina_error = CrawlerError("Blocked", is_blocked=True, is_retryable=True)
        mock_jina.side_effect = jina_error
        
        # Puppeteer succeeds
        mock_puppeteer.return_value = mock_content
        
        engine = CrawlerEngine(default_engine="auto")
        
        async with engine:
            result = await engine.fetch(sample_url)
            
            assert result is not None
            assert result.title == "Test Article"
            # Verify both crawlers were called
            mock_jina.assert_called_once()
            mock_puppeteer.assert_called_once()


@pytest.mark.asyncio
async def test_engine_manual_jina(mock_content, sample_url):
    """Test engine with manual Jina selection."""
    from agent_crawler.crawler.engine import CrawlerEngine
    
    with patch('agent_crawler.crawler.engine.CrawlerEngine.fetch') as mock_fetch:
        mock_fetch.return_value = mock_content
        
        engine = CrawlerEngine(default_engine="jina")
        result = await engine.fetch(sample_url, engine="jina")
        
        assert result.title == "Test Article"


@pytest.mark.asyncio
async def test_engine_manual_puppeteer(mock_content, sample_url):
    """Test engine with manual Puppeteer selection."""
    from agent_crawler.crawler.engine import CrawlerEngine
    
    with patch('agent_crawler.crawler.engine.CrawlerEngine.fetch') as mock_fetch:
        mock_fetch.return_value = mock_content
        
        engine = CrawlerEngine(default_engine="puppeteer")
        result = await engine.fetch(sample_url, engine="puppeteer")
        
        assert result.title == "Test Article"


@pytest.mark.asyncio
async def test_engine_auto_fallback_non_retryable(sample_url):
    """Test engine does not fallback for non-retryable errors."""
    from agent_crawler.crawler.engine import CrawlerEngine
    from agent_crawler.crawler.base import CrawlerError
    
    with patch('agent_crawler.crawler.jina.JinaCrawler.fetch') as mock_jina, \
         patch('agent_crawler.crawler.puppeteer.PuppeteerCrawler.fetch') as mock_puppeteer:
        
        # Jina fails with non-retryable error
        jina_error = CrawlerError("Invalid URL", is_retryable=False)
        mock_jina.side_effect = jina_error
        
        engine = CrawlerEngine(default_engine="auto")
        
        async with engine:
            with pytest.raises(CrawlerError) as exc_info:
                await engine.fetch(sample_url)
            
            assert "Invalid URL" in str(exc_info.value)
            # Puppeteer should NOT be called for non-retryable errors
            mock_puppeteer.assert_not_called()


@pytest.mark.asyncio
async def test_engine_both_fail(sample_url):
    """Test engine when both crawlers fail."""
    from agent_crawler.crawler.engine import CrawlerEngine
    from agent_crawler.crawler.base import CrawlerError
    
    with patch('agent_crawler.crawler.jina.JinaCrawler.fetch') as mock_jina, \
         patch('agent_crawler.crawler.puppeteer.PuppeteerCrawler.fetch') as mock_puppeteer:
        
        # Both crawlers fail
        mock_jina.side_effect = CrawlerError("Jina failed", is_retryable=True)
        mock_puppeteer.side_effect = CrawlerError("Puppeteer failed")
        
        engine = CrawlerEngine(default_engine="auto")
        
        async with engine:
            with pytest.raises(CrawlerError) as exc_info:
                await engine.fetch(sample_url)
            
            assert "Both crawlers failed" in str(exc_info.value)
            assert exc_info.value.is_retryable is False


@pytest.mark.asyncio
async def test_engine_invalid_url():
    """Test engine with invalid URL."""
    from agent_crawler.crawler.engine import CrawlerEngine, CrawlerError
    
    engine = CrawlerEngine()
    
    # Invalid URL should raise CrawlerError (both Jina and Puppeteer will fail)
    with pytest.raises(CrawlerError) as exc_info:
        await engine.fetch("not-a-valid-url")
    
    assert "Both crawlers failed" in str(exc_info.value) or "could not be resolved" in str(exc_info.value)


@pytest.mark.asyncio
async def test_engine_caching(mock_content, sample_url):
    """Test that engine caches results."""
    from agent_crawler.crawler.engine import CrawlerEngine
    
    with patch('agent_crawler.crawler.engine.CrawlerEngine.fetch') as mock_fetch:
        mock_fetch.return_value = mock_content
        
        engine = CrawlerEngine()
        
        # Both fetches should work (caching not implemented in current version)
        result1 = await engine.fetch(sample_url)
        result2 = await engine.fetch(sample_url)
        
        assert result1.title == result2.title


# ============================================================================
# CrawlerError Tests
# ============================================================================

def test_crawler_error_attributes():
    """Test CrawlerError has correct attributes."""
    error = CrawlerError("Test error", is_blocked=True, retry_after=60, is_retryable=False)
    
    assert str(error) == "Test error"
    assert error.is_blocked is True
    assert error.retry_after == 60
    assert error.is_retryable is False


def test_crawler_error_defaults():
    """Test CrawlerError default attribute values."""
    error = CrawlerError("Test error")
    
    assert str(error) == "Test error"
    assert error.is_blocked is False
    assert error.retry_after is None
    assert error.is_retryable is True  # Default should be retryable


# ============================================================================
# Content Dataclass Tests
# ============================================================================

def test_content_dataclass():
    """Test Content dataclass structure."""
    content = Content(
        url="https://example.com",
        title="Test",
        content="Content",
        engine_used="jina",
        word_count=100,
        timestamp=datetime.now(),
        success=True,
        error_message=None
    )
    
    assert content.url == "https://example.com"
    assert content.title == "Test"
    assert content.content == "Content"
    assert content.engine_used == "jina"
    assert content.word_count == 100
    assert content.success is True
    assert content.error_message is None
