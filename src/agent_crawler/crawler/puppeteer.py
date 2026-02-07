"""Puppeteer/Playwright crawler implementation."""

from datetime import datetime
from typing import Any, Optional, TYPE_CHECKING

from agent_crawler.crawler.base import BaseCrawler, Content, CrawlerError

if TYPE_CHECKING:
    from playwright.async_api import Browser, Page


class PuppeteerCrawler(BaseCrawler):
    """Playwright-based crawler using browser automation.
    
    Falls back to browser automation when Jina Reader fails
    or for JavaScript-heavy sites.
    """
    
    def __init__(self, headless: bool = True, timeout: int = 30) -> None:
        """Initialize Puppeteer crawler.
        
        Args:
            headless: Run browser in headless mode
            timeout: Request timeout in seconds
        """
        self.headless = headless
        self.timeout = timeout * 1000  # Convert to milliseconds for playwright
        self._browser: Optional["Browser"] = None
        self._playwright = None
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
    
    async def _get_browser(self) -> "Browser":
        """Get or launch browser instance with lazy loading."""
        if self._browser is None:
            try:
                from playwright.async_api import async_playwright
            except ImportError:
                raise CrawlerError(
                    "Playwright support requires 'playwright' package. "
                    "Install with: pip install agent-crawler[puppeteer]",
                    is_retryable=False  # Installation issue, won't help to retry
                )
            try:
                self._playwright = await async_playwright().start()
                self._browser = await self._playwright.chromium.launch(
                    headless=self.headless
                )
            except Exception as e:
                raise CrawlerError(
                    f"Failed to launch browser: {str(e)}",
                    is_retryable=False  # Browser launch issues won't fix with retry
                )
        return self._browser
    
    async def fetch(self, url: str, **kwargs: Any) -> Content:
        """Fetch content using Playwright browser automation.
        
        Args:
            url: URL to fetch
            **kwargs: Additional options
            
        Returns:
            Content dataclass with fetched data
            
        Raises:
            CrawlerError: If fetching fails
        """
        browser = None
        page = None
        
        try:
            browser = await self._get_browser()
            page = await browser.new_page()
            
            # Set timeout for navigation
            page.set_default_timeout(self.timeout)
            
            # Navigate to URL
            response = await page.goto(url, wait_until="networkidle")
            
            if response is None:
                raise CrawlerError(
                    f"Failed to navigate to {url}: no response",
                    is_retryable=False
                )
            
            if response.status >= 400:
                is_blocked = response.status == 403
                raise CrawlerError(
                    f"HTTP error {response.status} for {url}",
                    is_blocked=is_blocked,
                    is_retryable=False  # HTTP errors won't fix with different engine
                )
            
            # Extract page title
            title = await page.title()
            
            # Extract main content
            # Try to get the main content area first
            content_text = ""
            
            # Try common content selectors
            selectors = [
                "article",
                "main",
                "[role='main']",
                ".content",
                "#content",
                ".post-content",
                ".article-content",
                "body"
            ]
            
            for selector in selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        content_text = await element.inner_text()
                        if content_text and len(content_text.strip()) > 100:
                            break
                except Exception:
                    continue
            
            if not content_text:
                # Fallback: get body text
                content_text = await page.evaluate("document.body.innerText")
            
            # Convert to simple markdown (basic formatting)
            content_markdown = self._text_to_markdown(content_text, title)
            
            # Calculate word count
            word_count = len(content_text.split()) if content_text else 0
            
            return Content(
                url=url,
                title=title,
                content=content_markdown,
                engine_used="puppeteer",
                word_count=word_count,
                timestamp=datetime.now(),
                success=True
            )
            
        except CrawlerError:
            raise
        except Exception as e:
            raise CrawlerError(
                f"Browser error fetching {url}: {str(e)}",
                is_retryable=False  # Browser errors unlikely to fix with retry
            )
        finally:
            # Always close page
            if page:
                try:
                    await page.close()
                except Exception:
                    pass
    
    def _text_to_markdown(self, text: str, title: str) -> str:
        """Convert plain text to basic markdown format.
        
        Args:
            text: Raw text content
            title: Page title
            
        Returns:
            Markdown-formatted content
        """
        if not text:
            return ""
        
        lines = text.strip().split("\n")
        markdown_lines = []
        
        # Add title as header if present
        if title:
            markdown_lines.append(f"# {title}\n")
        
        for line in lines:
            line = line.strip()
            if not line:
                markdown_lines.append("")
            elif len(line) < 100 and line.endswith(":"):
                # Likely a heading
                markdown_lines.append(f"## {line[:-1]}")
            else:
                markdown_lines.append(line)
        
        return "\n".join(markdown_lines)
    
    async def health_check(self) -> bool:
        """Check Puppeteer/browser availability.
        
        Returns:
            True if browser can be launched
        """
        try:
            browser = await self._get_browser()
            return browser.is_connected()
        except Exception:
            return False
    
    async def close(self) -> None:
        """Close browser instance."""
        if self._browser:
            try:
                await self._browser.close()
            except Exception:
                pass
            self._browser = None
        
        if self._playwright:
            try:
                await self._playwright.stop()
            except Exception:
                pass
            self._playwright = None
