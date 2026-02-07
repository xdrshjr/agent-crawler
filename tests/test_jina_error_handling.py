"""
Extended tests for JinaCrawler error handling and edge cases.

QA Engineer 2 - Testing focus:
1. JinaCrawler.fetch() error handling
2. CrawlerError various scenarios (blocked, retry_after)
3. Edge cases and boundary conditions
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch, MagicMock, Mock
import httpx

from agent_crawler.crawler.base import Content, CrawlerError
from agent_crawler.crawler.jina import JinaCrawler


# ============================================================================
# JinaCrawler.fetch() Error Handling Tests
# ============================================================================

class TestJinaCrawlerErrorHandling:
    """Comprehensive tests for JinaCrawler error handling scenarios."""

    @pytest.mark.asyncio
    async def test_fetch_http_403_blocked(self):
        """Test 403 Forbidden error with is_blocked flag."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 403
            mock_response.text = "Access denied - blocked by site"
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://blocked-site.com")
            
            error = exc_info.value
            assert error.is_blocked is True
            assert error.is_retryable is True  # Should try Puppeteer fallback
            assert "403" in str(error) or "blocked" in str(error).lower()
            assert "Access denied" in str(error)

    @pytest.mark.asyncio
    async def test_fetch_http_429_rate_limit_with_retry_after(self):
        """Test 429 rate limit with Retry-After header."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_response.headers = {"Retry-After": "120"}
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://rate-limited.com")
            
            error = exc_info.value
            assert error.is_blocked is True
            assert error.retry_after == 120
            assert error.is_retryable is True

    @pytest.mark.asyncio
    async def test_fetch_http_429_rate_limit_default_retry(self):
        """Test 429 rate limit without Retry-After header uses default."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_response.headers = {}  # No Retry-After header
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://rate-limited.com")
            
            error = exc_info.value
            assert error.is_blocked is True
            assert error.retry_after == 60  # Default value

    @pytest.mark.asyncio
    async def test_fetch_http_400_bad_request(self):
        """Test 400 Bad Request error handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 400
            mock_response.text = "Bad request"
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            error = exc_info.value
            assert error.is_retryable is True
            assert "400" in str(error)

    @pytest.mark.asyncio
    async def test_fetch_http_401_unauthorized(self):
        """Test 401 Unauthorized error handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 401
            mock_response.text = "Unauthorized"
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            error = exc_info.value
            assert error.is_retryable is True
            assert "401" in str(error)

    @pytest.mark.asyncio
    async def test_fetch_http_500_server_error(self):
        """Test 500 Internal Server Error handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 500
            mock_response.text = "Internal Server Error"
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            error = exc_info.value
            assert error.is_retryable is True
            assert "500" in str(error)

    @pytest.mark.asyncio
    async def test_fetch_http_502_bad_gateway(self):
        """Test 502 Bad Gateway error handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 502
            mock_response.text = "Bad Gateway"
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            error = exc_info.value
            assert error.is_retryable is True

    @pytest.mark.asyncio
    async def test_fetch_http_503_service_unavailable(self):
        """Test 503 Service Unavailable error handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 503
            mock_response.text = "Service Unavailable"
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            error = exc_info.value
            assert error.is_retryable is True

    @pytest.mark.asyncio
    async def test_fetch_http_504_gateway_timeout(self):
        """Test 504 Gateway Timeout error handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 504
            mock_response.text = "Gateway Timeout"
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            error = exc_info.value
            assert error.is_retryable is True

    @pytest.mark.asyncio
    async def test_fetch_timeout_exception(self):
        """Test httpx.TimeoutException handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_get.side_effect = httpx.TimeoutException("Request timed out after 30s")
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://slow-site.com")
            
            error = exc_info.value
            assert "timeout" in str(error).lower()
            assert error.is_retryable is True

    @pytest.mark.asyncio
    async def test_fetch_connect_timeout(self):
        """Test httpx.ConnectTimeout handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_get.side_effect = httpx.ConnectTimeout("Connection timed out")
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://unreachable.com")
            
            error = exc_info.value
            assert error.is_retryable is True

    @pytest.mark.asyncio
    async def test_fetch_read_timeout(self):
        """Test httpx.ReadTimeout handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_get.side_effect = httpx.ReadTimeout("Read operation timed out")
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://slow-response.com")
            
            error = exc_info.value
            assert error.is_retryable is True

    @pytest.mark.asyncio
    async def test_fetch_network_error(self):
        """Test httpx.NetworkError handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_get.side_effect = httpx.NetworkError("Connection failed")
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            error = exc_info.value
            assert "network" in str(error).lower()
            assert error.is_retryable is True

    @pytest.mark.asyncio
    async def test_fetch_connect_error(self):
        """Test httpx.ConnectError handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_get.side_effect = httpx.ConnectError("Connection refused")
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            error = exc_info.value
            assert error.is_retryable is True

    @pytest.mark.asyncio
    async def test_fetch_http_status_error(self):
        """Test httpx.HTTPStatusError handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_get.side_effect = httpx.HTTPStatusError(
                "Server error",
                request=MagicMock(),
                response=MagicMock(status_code=500)
            )
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            error = exc_info.value
            assert error.is_retryable is True

    @pytest.mark.asyncio
    async def test_fetch_unexpected_exception(self):
        """Test unexpected exception handling."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_get.side_effect = RuntimeError("Unexpected error")
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            error = exc_info.value
            assert "unexpected" in str(error).lower()


# ============================================================================
# CrawlerError Attribute Tests
# ============================================================================

class TestCrawlerErrorAttributes:
    """Tests for CrawlerError attributes and behavior."""

    def test_error_blocked_true(self):
        """Test CrawlerError with is_blocked=True."""
        error = CrawlerError("Access blocked", is_blocked=True)
        assert error.is_blocked is True
        assert error.retry_after is None
        assert error.is_retryable is True

    def test_error_blocked_with_retry_after(self):
        """Test CrawlerError with both is_blocked and retry_after."""
        error = CrawlerError("Rate limited", is_blocked=True, retry_after=300)
        assert error.is_blocked is True
        assert error.retry_after == 300
        assert error.is_retryable is True

    def test_error_not_retryable(self):
        """Test CrawlerError that is not retryable."""
        error = CrawlerError("Permanent error", is_retryable=False)
        assert error.is_retryable is False
        assert error.is_blocked is False

    def test_error_str_representation(self):
        """Test CrawlerError string representation."""
        error = CrawlerError("Test error message")
        assert str(error) == "Test error message"

    def test_error_inheritance(self):
        """Test CrawlerError inherits from Exception."""
        error = CrawlerError("Test")
        assert isinstance(error, Exception)

    def test_error_all_attributes_set(self):
        """Test CrawlerError with all attributes explicitly set."""
        error = CrawlerError(
            message="Complex error",
            is_blocked=True,
            retry_after=120,
            is_retryable=True
        )
        assert str(error) == "Complex error"
        assert error.is_blocked is True
        assert error.retry_after == 120
        assert error.is_retryable is True


# ============================================================================
# Jina Response Parsing Tests
# ============================================================================

class TestJinaResponseParsing:
    """Tests for Jina response parsing edge cases."""

    @pytest.mark.asyncio
    async def test_parse_empty_response(self):
        """Test handling of empty response."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = ""
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            assert "empty" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_parse_whitespace_only_response(self):
        """Test handling of whitespace-only response."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = "   \n\t   "
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            assert "empty" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_parse_missing_title(self):
        """Test parsing response without title."""
        crawler = JinaCrawler()
        
        text_response = """URL Source: https://example.com

Published Time: 2024-01-01

Markdown Content:
This is content without a title."""
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = text_response
            mock_get.return_value = mock_response
            
            result = await crawler.fetch("https://example.com")
            assert result.title == ""
            assert result.success is True

    @pytest.mark.asyncio
    async def test_parse_missing_url_source(self):
        """Test parsing response without URL source."""
        crawler = JinaCrawler()
        
        text_response = """Title: Test Article

Published Time: 2024-01-01

Markdown Content:
This is the content."""
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = text_response
            mock_get.return_value = mock_response
            
            result = await crawler.fetch("https://example.com")
            assert result.success is True
            assert "This is the content" in result.content

    @pytest.mark.asyncio
    async def test_parse_missing_published_time(self):
        """Test parsing response without published time."""
        crawler = JinaCrawler()
        
        text_response = """Title: Test Article

URL Source: https://example.com

Markdown Content:
This is the content."""
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = text_response
            mock_get.return_value = mock_response
            
            result = await crawler.fetch("https://example.com")
            assert result.success is True

    @pytest.mark.asyncio
    async def test_parse_content_with_special_characters(self):
        """Test parsing content with special characters."""
        crawler = JinaCrawler()
        
        text_response = """Title: Special chars: <>&"'

URL Source: https://example.com

Markdown Content:
Content with <html> & "quotes" and 'apostrophes'."""
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = text_response
            mock_get.return_value = mock_response
            
            result = await crawler.fetch("https://example.com")
            assert result.success is True
            assert "<html>" in result.content

    @pytest.mark.asyncio
    async def test_parse_multiline_content(self):
        """Test parsing multi-line content."""
        crawler = JinaCrawler()
        
        text_response = """Title: Multi-line Article

URL Source: https://example.com

Markdown Content:
Line 1
Line 2
Line 3

Paragraph 2 line 1
Paragraph 2 line 2"""
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = text_response
            mock_get.return_value = mock_response
            
            result = await crawler.fetch("https://example.com")
            assert result.success is True
            assert "Line 1" in result.content
            assert "Paragraph 2" in result.content

    @pytest.mark.asyncio
    async def test_parse_unicode_content(self):
        """Test parsing content with unicode characters."""
        crawler = JinaCrawler()
        
        text_response = """Title: Unicode测试

URL Source: https://example.com

Markdown Content:
This is 中文内容 with émojis 🎉 and ñ characters."""
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = text_response
            mock_get.return_value = mock_response
            
            result = await crawler.fetch("https://example.com")
            assert result.success is True
            assert "中文内容" in result.content
            assert "🎉" in result.content


# ============================================================================
# JinaCrawler Client Management Tests
# ============================================================================

class TestJinaClientManagement:
    """Tests for JinaCrawler client lifecycle management."""

    @pytest.mark.asyncio
    async def test_client_created_with_api_key(self):
        """Test client is created with API key header."""
        crawler = JinaCrawler(api_key="test-api-key")
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=MagicMock(
                status_code=200,
                text="Title: Test\n\nMarkdown Content:\nContent"
            ))
            mock_client_class.return_value = mock_client
            
            await crawler.fetch("https://example.com")
            
            # Verify client was created with auth header
            call_kwargs = mock_client_class.call_args.kwargs
            assert "headers" in call_kwargs
            assert call_kwargs["headers"]["Authorization"] == "Bearer test-api-key"

    @pytest.mark.asyncio
    async def test_client_created_without_api_key(self):
        """Test client is created without auth header when no API key."""
        crawler = JinaCrawler(api_key="")
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=MagicMock(
                status_code=200,
                text="Title: Test\n\nMarkdown Content:\nContent"
            ))
            mock_client_class.return_value = mock_client
            
            await crawler.fetch("https://example.com")
            
            call_kwargs = mock_client_class.call_args.kwargs
            # Should not have Authorization header
            if "headers" in call_kwargs:
                assert "Authorization" not in call_kwargs.get("headers", {})

    @pytest.mark.asyncio
    async def test_client_reuse(self):
        """Test client is reused across multiple requests."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = "Title: Test\n\nMarkdown Content:\nContent"
            mock_get.return_value = mock_response
            
            # First request
            await crawler.fetch("https://example.com/1")
            # Second request
            await crawler.fetch("https://example.com/2")
            
            # Both requests should use same client (single mock)
            assert mock_get.call_count == 2

    @pytest.mark.asyncio
    async def test_client_close(self):
        """Test client is properly closed."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient') as mock_client_class:
            mock_client = MagicMock()
            mock_client.get = AsyncMock(return_value=MagicMock(
                status_code=200,
                text="Title: Test\n\nMarkdown Content:\nContent"
            ))
            mock_client.aclose = AsyncMock()
            mock_client_class.return_value = mock_client
            
            await crawler.fetch("https://example.com")
            await crawler.close()
            
            mock_client.aclose.assert_called_once()

    @pytest.mark.asyncio
    async def test_health_check_success(self):
        """Test successful health check."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.head') as mock_head:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_head.return_value = mock_response
            
            result = await crawler.health_check()
            assert result is True

    @pytest.mark.asyncio
    async def test_health_check_failure(self):
        """Test failed health check."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.head') as mock_head:
            mock_response = MagicMock()
            mock_response.status_code = 503
            mock_head.return_value = mock_response
            
            result = await crawler.health_check()
            assert result is False

    @pytest.mark.asyncio
    async def test_health_check_exception(self):
        """Test health check with exception."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.head') as mock_head:
            mock_head.side_effect = httpx.NetworkError("Connection failed")
            
            result = await crawler.health_check()
            assert result is False


# ============================================================================
# URL Format Tests
# ============================================================================

class TestJinaUrlFormatting:
    """Tests for URL formatting in Jina API calls."""

    @pytest.mark.asyncio
    async def test_http_url_formatting(self):
        """Test HTTP URL is correctly formatted."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = "Title: Test\n\nMarkdown Content:\nContent"
            mock_get.return_value = mock_response
            
            await crawler.fetch("http://example.com")
            
            call_args = mock_get.call_args
            assert "r.jina.ai/http://http://example.com" in str(call_args)

    @pytest.mark.asyncio
    async def test_https_url_formatting(self):
        """Test HTTPS URL is correctly formatted."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = "Title: Test\n\nMarkdown Content:\nContent"
            mock_get.return_value = mock_response
            
            await crawler.fetch("https://example.com")
            
            call_args = mock_get.call_args
            assert "r.jina.ai/http://https://example.com" in str(call_args)

    @pytest.mark.asyncio
    async def test_url_with_path_and_query(self):
        """Test URL with path and query parameters."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = "Title: Test\n\nMarkdown Content:\nContent"
            mock_get.return_value = mock_response
            
            url = "https://example.com/path/to/page?param1=value1&param2=value2"
            await crawler.fetch(url)
            
            call_args = mock_get.call_args
            assert "example.com/path/to/page" in str(call_args)

    @pytest.mark.asyncio
    async def test_url_with_special_characters(self):
        """Test URL with special characters is handled."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = "Title: Test\n\nMarkdown Content:\nContent"
            mock_get.return_value = mock_response
            
            url = "https://example.com/page-with-dashes_and_underscores"
            await crawler.fetch(url)
            
            call_args = mock_get.call_args
            assert "example.com/page-with-dashes_and_underscores" in str(call_args)


# ============================================================================
# Word Count Tests
# ============================================================================

class TestJinaWordCount:
    """Tests for word count calculation."""

    @pytest.mark.asyncio
    async def test_word_count_basic(self):
        """Test basic word count."""
        crawler = JinaCrawler()
        
        text_response = """Title: Test

Markdown Content:
This is a test with seven words."""
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = text_response
            mock_get.return_value = mock_response
            
            result = await crawler.fetch("https://example.com")
            # "This is a test with seven words." = 7 words
            assert result.word_count == 7

    @pytest.mark.asyncio
    async def test_word_count_empty_raises_error(self):
        """Test empty content raises CrawlerError (expected behavior)."""
        crawler = JinaCrawler()
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = "Title: Test\n\nMarkdown Content:\n"
            mock_get.return_value = mock_response
            
            with pytest.raises(CrawlerError) as exc_info:
                await crawler.fetch("https://example.com")
            
            assert "empty" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_word_count_multiline(self):
        """Test word count with multiline content."""
        crawler = JinaCrawler()
        
        text_response = """Title: Test

Markdown Content:
Line one has four words.
Line two also has four words."""
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = text_response
            mock_get.return_value = mock_response
            
            result = await crawler.fetch("https://example.com")
            # "Line one has four words. Line two also has four words."
            # = 11 words (Line appears twice)
            assert result.word_count == 11

    @pytest.mark.asyncio
    async def test_word_count_with_punctuation(self):
        """Test word count handles punctuation correctly."""
        crawler = JinaCrawler()
        
        text_response = """Title: Test

Markdown Content:
Hello, world! How are you?"""
        
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = text_response
            mock_get.return_value = mock_response
            
            result = await crawler.fetch("https://example.com")
            # split() handles punctuation as part of words
            assert result.word_count == 5
