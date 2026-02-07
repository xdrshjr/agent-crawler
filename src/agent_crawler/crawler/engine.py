"""Crawler engine dispatcher with auto-fallback."""

from typing import Optional, Literal
import logging

from agent_crawler.crawler.base import BaseCrawler, Content, CrawlerError
from agent_crawler.crawler.jina import JinaCrawler
from agent_crawler.crawler.puppeteer import PuppeteerCrawler

logger = logging.getLogger(__name__)


class CrawlerEngine:
    """Engine that dispatches to appropriate crawler with auto-fallback.
    
    Priority order when engine='auto':
    1. Try Jina Reader (fast, free)
    2. Fall back to Puppeteer if Jina fails with a retryable error
    
    The engine intelligently caches crawler instances and only falls back
    when the error might be resolved by using a different method.
    """
    
    def __init__(self, default_engine: str = "auto") -> None:
        """Initialize crawler engine.
        
        Args:
            default_engine: Default engine to use (auto, jina, puppeteer)
        """
        self.default_engine = default_engine
        self._jina: Optional[JinaCrawler] = None
        self._puppeteer: Optional[PuppeteerCrawler] = None
    
    def _get_jina(self) -> JinaCrawler:
        """Get or create Jina crawler instance."""
        if self._jina is None:
            self._jina = JinaCrawler()
        return self._jina
    
    def _get_puppeteer(self) -> PuppeteerCrawler:
        """Get or create Puppeteer crawler instance."""
        if self._puppeteer is None:
            self._puppeteer = PuppeteerCrawler()
        return self._puppeteer
    
    async def fetch(
        self,
        url: str,
        engine: Optional[Literal["auto", "jina", "puppeteer"]] = None
    ) -> Content:
        """Fetch content from URL with automatic fallback.
        
        Args:
            url: URL to fetch
            engine: Engine to use (overrides default)
            
        Returns:
            Content dataclass with results
            
        Raises:
            CrawlerError: If all engines fail to fetch the URL
        """
        engine_to_use = engine or self.default_engine
        
        if engine_to_use == "jina":
            # Use Jina only
            jina = self._get_jina()
            return await jina.fetch(url)
            
        elif engine_to_use == "puppeteer":
            # Use Puppeteer only
            puppeteer = self._get_puppeteer()
            return await puppeteer.fetch(url)
                
        else:  # engine_to_use == "auto"
            return await self._fetch_with_fallback(url)
    
    async def _fetch_with_fallback(self, url: str) -> Content:
        """Fetch with automatic fallback from Jina to Puppeteer.
        
        Args:
            url: URL to fetch
            
        Returns:
            Content dataclass with results
            
        Raises:
            CrawlerError: If both engines fail
        """
        jina = self._get_jina()
        jina_error = None
        
        # Try Jina first
        try:
            logger.debug(f"Attempting to fetch {url} with Jina")
            return await jina.fetch(url)
            
        except CrawlerError as e:
            jina_error = e
            
            # Only fallback if the error is retryable
            if not e.is_retryable:
                logger.debug(f"Jina failed with non-retryable error for {url}: {e}")
                raise
            
            logger.info(f"Jina failed for {url}, falling back to Puppeteer: {e}")
        
        # Jina failed with retryable error, try Puppeteer
        puppeteer = self._get_puppeteer()
        
        try:
            result = await puppeteer.fetch(url)
            logger.info(f"Successfully fetched {url} with Puppeteer fallback")
            return result
            
        except CrawlerError as e:
            # Both engines failed
            raise CrawlerError(
                f"Both crawlers failed for {url}. "
                f"Jina error: {str(jina_error)}. "
                f"Puppeteer error: {str(e)}",
                is_blocked=(jina_error.is_blocked or e.is_blocked),
                is_retryable=False  # Both failed, no point retrying
            )
    
    async def health_check(self, engine: Literal["jina", "puppeteer"] = "jina") -> bool:
        """Check if specified crawler is healthy.
        
        Args:
            engine: Which crawler to check
            
        Returns:
            True if crawler is healthy
        """
        if engine == "jina":
            return await self._get_jina().health_check()
        else:
            return await self._get_puppeteer().health_check()
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit - clean up all crawlers."""
        await self.close()
    
    async def close(self) -> None:
        """Close all crawler instances."""
        if self._jina:
            try:
                await self._jina.close()
            except Exception:
                pass
            self._jina = None
            
        if self._puppeteer:
            try:
                await self._puppeteer.close()
            except Exception:
                pass
            self._puppeteer = None
