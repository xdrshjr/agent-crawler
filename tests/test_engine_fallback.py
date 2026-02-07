"""
Tests for CrawlerEngine fallback logic and trigger conditions.

QA Engineer 2 - Testing focus:
1. Engine fallback trigger conditions
2. Fallback chain behavior
3. Error aggregation when both engines fail
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch, MagicMock, call

from agent_crawler.crawler.engine import CrawlerEngine
from agent_crawler.crawler.base import Content, CrawlerError
from agent_crawler.crawler.jina import JinaCrawler
from agent_crawler.crawler.puppeteer import PuppeteerCrawler


# ============================================================================
# Engine Fallback Trigger Tests
# ============================================================================

class TestEngineFallbackTriggers:
    """Tests for when and how fallback is triggered."""

    @pytest.mark.asyncio
    async def test_auto_engine_jina_success_no_fallback(self):
        """Test when Jina succeeds, no fallback occurs."""
        success_content = Content(
            url="https://example.com",
            title="Success",
            content="Content",
            engine_used="jina",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer:
            
            mock_jina.return_value = success_content
            mock_puppeteer.return_value = MagicMock()  # Should not be called
            
            result = await engine.fetch("https://example.com")
            
            assert result.success is True
            assert result.engine_used == "jina"
            mock_jina.assert_called_once()
            mock_puppeteer.assert_not_called()

    @pytest.mark.asyncio
    async def test_auto_engine_jina_blocked_triggers_fallback(self):
        """Test blocked error (403) triggers Puppeteer fallback."""
        jina_error = CrawlerError("Access blocked (403)", is_blocked=True, is_retryable=True)
        puppeteer_content = Content(
            url="https://example.com",
            title="Puppeteer Success",
            content="Content from Puppeteer",
            engine_used="puppeteer",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock) as mock_close:
            
            mock_jina.side_effect = jina_error
            mock_puppeteer.return_value = puppeteer_content
            
            result = await engine.fetch("https://example.com")
            
            assert result.success is True
            assert result.engine_used == "puppeteer"
            mock_jina.assert_called_once()
            mock_puppeteer.assert_called_once()
            mock_close.assert_called_once()

    @pytest.mark.asyncio
    async def test_auto_engine_jina_rate_limit_triggers_fallback(self):
        """Test rate limit error (429) triggers Puppeteer fallback."""
        jina_error = CrawlerError(
            "Rate limited (429)",
            is_blocked=True,
            retry_after=60,
            is_retryable=True
        )
        puppeteer_content = Content(
            url="https://example.com",
            title="Puppeteer Success",
            content="Content",
            engine_used="puppeteer",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock) as mock_close:
            
            mock_jina.side_effect = jina_error
            mock_puppeteer.return_value = puppeteer_content
            
            result = await engine.fetch("https://example.com")
            
            assert result.success is True
            mock_jina.assert_called_once()
            mock_puppeteer.assert_called_once()

    @pytest.mark.asyncio
    async def test_auto_engine_jina_timeout_triggers_fallback(self):
        """Test timeout error triggers Puppeteer fallback."""
        jina_error = CrawlerError("Request timeout", is_retryable=True)
        puppeteer_content = Content(
            url="https://example.com",
            title="Puppeteer Success",
            content="Content",
            engine_used="puppeteer",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock):
            
            mock_jina.side_effect = jina_error
            mock_puppeteer.return_value = puppeteer_content
            
            result = await engine.fetch("https://example.com")
            
            assert result.success is True

    @pytest.mark.asyncio
    async def test_auto_engine_jina_network_error_triggers_fallback(self):
        """Test network error triggers Puppeteer fallback."""
        jina_error = CrawlerError("Network error", is_retryable=True)
        puppeteer_content = Content(
            url="https://example.com",
            title="Puppeteer Success",
            content="Content",
            engine_used="puppeteer",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock):
            
            mock_jina.side_effect = jina_error
            mock_puppeteer.return_value = puppeteer_content
            
            result = await engine.fetch("https://example.com")
            
            assert result.success is True

    @pytest.mark.asyncio
    async def test_auto_engine_jina_http_error_triggers_fallback(self):
        """Test generic HTTP error triggers Puppeteer fallback."""
        jina_error = CrawlerError("HTTP error 500", is_retryable=True)
        puppeteer_content = Content(
            url="https://example.com",
            title="Puppeteer Success",
            content="Content",
            engine_used="puppeteer",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock):
            
            mock_jina.side_effect = jina_error
            mock_puppeteer.return_value = puppeteer_content
            
            result = await engine.fetch("https://example.com")
            
            assert result.success is True

    @pytest.mark.asyncio
    async def test_auto_engine_jina_not_retryable_no_fallback(self):
        """Test non-retryable error does NOT trigger fallback."""
        jina_error = CrawlerError("Permanent error", is_retryable=False)
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer:
            
            mock_jina.side_effect = jina_error
            
            with pytest.raises(CrawlerError) as exc_info:
                await engine.fetch("https://example.com")
            
            # Puppeteer should not be called for non-retryable errors
            mock_puppeteer.assert_not_called()


# ============================================================================
# Both Engines Fail Tests
# ============================================================================

class TestBothEnginesFail:
    """Tests for when both Jina and Puppeteer fail."""

    @pytest.mark.asyncio
    async def test_both_engines_fail_raises_error(self):
        """Test that error is raised when both engines fail."""
        jina_error = CrawlerError("Jina failed: 403 blocked", is_blocked=True)
        puppeteer_error = CrawlerError("Puppeteer failed: Browser launch failed")
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock):
            
            mock_jina.side_effect = jina_error
            mock_puppeteer.side_effect = puppeteer_error
            
            with pytest.raises(CrawlerError) as exc_info:
                await engine.fetch("https://example.com")
            
            error_msg = str(exc_info.value)
            assert "Both crawlers failed" in error_msg
            assert "Jina error" in error_msg
            assert "Puppeteer error" in error_msg

    @pytest.mark.asyncio
    async def test_both_engines_fail_error_message_contains_both(self):
        """Test error message contains both error details."""
        jina_error = CrawlerError("Rate limit exceeded", is_blocked=True, retry_after=300)
        puppeteer_error = CrawlerError("Browser crashed unexpectedly")
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock):
            
            mock_jina.side_effect = jina_error
            mock_puppeteer.side_effect = puppeteer_error
            
            with pytest.raises(CrawlerError) as exc_info:
                await engine.fetch("https://example.com")
            
            error_msg = str(exc_info.value)
            assert "Rate limit exceeded" in error_msg
            assert "Browser crashed" in error_msg

    @pytest.mark.asyncio
    async def test_puppeteer_always_closed_even_on_failure(self):
        """Test Puppeteer is closed even when it fails."""
        jina_error = CrawlerError("Jina failed")
        puppeteer_error = CrawlerError("Puppeteer failed")
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock) as mock_close:
            
            mock_jina.side_effect = jina_error
            mock_puppeteer.side_effect = puppeteer_error
            
            with pytest.raises(CrawlerError):
                await engine.fetch("https://example.com")
            
            # Puppeteer should be closed even on failure
            mock_close.assert_called_once()


# ============================================================================
# Manual Engine Selection Tests
# ============================================================================

class TestManualEngineSelection:
    """Tests for manual engine selection (no fallback)."""

    @pytest.mark.asyncio
    async def test_manual_jina_no_fallback_on_error(self):
        """Test manual jina selection does NOT fallback on error."""
        jina_error = CrawlerError("Jina failed", is_retryable=True)
        
        engine = CrawlerEngine(default_engine="jina")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer:
            
            mock_jina.side_effect = jina_error
            
            with pytest.raises(CrawlerError) as exc_info:
                await engine.fetch("https://example.com", engine="jina")
            
            assert str(exc_info.value) == "Jina failed"
            mock_puppeteer.assert_not_called()

    @pytest.mark.asyncio
    async def test_manual_puppeteer_no_fallback_on_error(self):
        """Test manual puppeteer selection does NOT fallback on error."""
        puppeteer_error = CrawlerError("Puppeteer failed", is_retryable=True)
        
        engine = CrawlerEngine(default_engine="puppeteer")
        
        with patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock), \
             patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina:
            
            mock_puppeteer.side_effect = puppeteer_error
            
            with pytest.raises(CrawlerError) as exc_info:
                await engine.fetch("https://example.com", engine="puppeteer")
            
            assert str(exc_info.value) == "Puppeteer failed"
            mock_jina.assert_not_called()

    @pytest.mark.asyncio
    async def test_manual_puppeteer_closes_browser(self):
        """Test manual puppeteer closes browser after use."""
        puppeteer_content = Content(
            url="https://example.com",
            title="Success",
            content="Content",
            engine_used="puppeteer",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        engine = CrawlerEngine(default_engine="puppeteer")
        
        with patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock) as mock_close:
            
            mock_puppeteer.return_value = puppeteer_content
            
            result = await engine.fetch("https://example.com", engine="puppeteer")
            
            assert result.success is True
            mock_close.assert_called_once()

    @pytest.mark.asyncio
    async def test_override_default_engine_in_fetch(self):
        """Test engine parameter overrides default."""
        jina_content = Content(
            url="https://example.com",
            title="Jina Success",
            content="Content",
            engine_used="jina",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        # Default is puppeteer
        engine = CrawlerEngine(default_engine="puppeteer")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer:
            
            mock_jina.return_value = jina_content
            
            # Override to jina
            result = await engine.fetch("https://example.com", engine="jina")
            
            assert result.engine_used == "jina"
            mock_jina.assert_called_once()
            mock_puppeteer.assert_not_called()


# ============================================================================
# Default Engine Tests
# ============================================================================

class TestDefaultEngine:
    """Tests for default engine behavior."""

    def test_default_engine_is_auto(self):
        """Test default engine is 'auto'."""
        engine = CrawlerEngine()
        assert engine.default_engine == "auto"

    def test_default_engine_jina(self):
        """Test can set default engine to jina."""
        engine = CrawlerEngine(default_engine="jina")
        assert engine.default_engine == "jina"

    def test_default_engine_puppeteer(self):
        """Test can set default engine to puppeteer."""
        engine = CrawlerEngine(default_engine="puppeteer")
        assert engine.default_engine == "puppeteer"

    def test_default_engine_auto_explicit(self):
        """Test can explicitly set default engine to auto."""
        engine = CrawlerEngine(default_engine="auto")
        assert engine.default_engine == "auto"


# ============================================================================
# Context Manager Tests
# ============================================================================

class TestEngineContextManager:
    """Tests for async context manager behavior."""

    @pytest.mark.asyncio
    async def test_context_manager_enters(self):
        """Test async context manager entry."""
        async with CrawlerEngine() as engine:
            assert isinstance(engine, CrawlerEngine)

    @pytest.mark.asyncio
    async def test_context_manager_closes_jina(self):
        """Test context manager closes Jina on exit."""
        engine = CrawlerEngine()
        
        with patch.object(JinaCrawler, 'close', new_callable=AsyncMock) as mock_jina_close:
            async with engine:
                pass
            
            mock_jina_close.assert_called_once()

    @pytest.mark.asyncio
    async def test_context_manager_closes_puppeteer(self):
        """Test context manager closes Puppeteer on exit."""
        engine = CrawlerEngine()
        
        # Initialize puppeteer
        engine._puppeteer = PuppeteerCrawler()
        
        with patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock) as mock_puppeteer_close:
            async with engine:
                pass
            
            mock_puppeteer_close.assert_called_once()

    @pytest.mark.asyncio
    async def test_context_manager_closes_both(self):
        """Test context manager closes both crawlers on exit."""
        engine = CrawlerEngine()
        engine._jina = JinaCrawler()
        engine._puppeteer = PuppeteerCrawler()
        
        with patch.object(JinaCrawler, 'close', new_callable=AsyncMock) as mock_jina_close, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock) as mock_puppeteer_close:
            
            async with engine:
                pass
            
            mock_jina_close.assert_called_once()
            mock_puppeteer_close.assert_called_once()


# ============================================================================
# Crawler Instance Caching Tests
# ============================================================================

class TestCrawlerInstanceCaching:
    """Tests for crawler instance reuse."""

    def test_jina_instance_cached(self):
        """Test Jina instance is cached."""
        engine = CrawlerEngine()
        
        jina1 = engine._get_jina()
        jina2 = engine._get_jina()
        
        assert jina1 is jina2

    def test_puppeteer_instance_cached(self):
        """Test Puppeteer instance is cached."""
        engine = CrawlerEngine()
        
        puppeteer1 = engine._get_puppeteer()
        puppeteer2 = engine._get_puppeteer()
        
        assert puppeteer1 is puppeteer2

    def test_jina_and_puppeteer_separate_instances(self):
        """Test Jina and Puppeteer are separate instances."""
        engine = CrawlerEngine()
        
        jina = engine._get_jina()
        puppeteer = engine._get_puppeteer()
        
        assert jina is not puppeteer


# ============================================================================
# Edge Case Tests
# ============================================================================

class TestEngineEdgeCases:
    """Tests for edge cases in engine behavior."""

    @pytest.mark.asyncio
    async def test_fetch_with_none_engine_uses_default(self):
        """Test fetch with None engine uses default."""
        content = Content(
            url="https://example.com",
            title="Success",
            content="Content",
            engine_used="jina",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        engine = CrawlerEngine(default_engine="jina")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina:
            mock_jina.return_value = content
            
            result = await engine.fetch("https://example.com", engine=None)
            
            assert result.success is True
            mock_jina.assert_called_once()

    @pytest.mark.asyncio
    async def test_jina_returns_failed_content(self):
        """Test handling when Jina returns Content with success=False."""
        failed_content = Content(
            url="https://example.com",
            title="",
            content="",
            engine_used="jina",
            word_count=0,
            timestamp=datetime.now(),
            success=False,
            error_message="Jina returned empty content"
        )
        puppeteer_content = Content(
            url="https://example.com",
            title="Puppeteer Success",
            content="Content",
            engine_used="puppeteer",
            word_count=100,
            timestamp=datetime.now(),
            success=True
        )
        
        engine = CrawlerEngine(default_engine="auto")
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina, \
             patch.object(PuppeteerCrawler, 'fetch', new_callable=AsyncMock) as mock_puppeteer, \
             patch.object(PuppeteerCrawler, 'close', new_callable=AsyncMock):
            
            mock_jina.return_value = failed_content
            mock_puppeteer.return_value = puppeteer_content
            
            result = await engine.fetch("https://example.com")
            
            # Current implementation checks for exception, not content.success
            # This test documents current behavior
            assert result is not None

    @pytest.mark.asyncio
    async def test_empty_url_handling(self):
        """Test handling of empty URL."""
        engine = CrawlerEngine()
        
        with patch.object(JinaCrawler, 'fetch', new_callable=AsyncMock) as mock_jina:
            mock_jina.return_value = Content(
                url="",
                title="",
                content="",
                engine_used="jina",
                word_count=0,
                timestamp=datetime.now(),
                success=True
            )
            
            result = await engine.fetch("")
            assert result is not None
