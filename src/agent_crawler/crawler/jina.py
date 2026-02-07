"""Jina Reader crawler implementation."""

import httpx
import re
from datetime import datetime
from typing import Any

from agent_crawler.crawler.base import BaseCrawler, Content, CrawlerError


class JinaCrawler(BaseCrawler):
    """Jina Reader API crawler.
    
    Uses Jina AI's free Reader API to extract content from URLs.
    Fast and free tier available.
    """
    
    BASE_URL = "https://r.jina.ai/http://"
    TIMEOUT = 30.0
    
    def __init__(self, api_key: str = "") -> None:
        """Initialize Jina crawler.
        
        Args:
            api_key: Optional Jina API key for higher rate limits
        """
        self.api_key = api_key
        self._client: httpx.AsyncClient | None = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create httpx client."""
        if self._client is None:
            headers = {}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            self._client = httpx.AsyncClient(
                timeout=self.TIMEOUT,
                headers=headers,
                follow_redirects=True
            )
        return self._client
    
    def _parse_jina_response(self, text: str) -> dict[str, str]:
        """Parse Jina Reader API text response.
        
        Jina returns content in this format:
            Title: <title>
            
            URL Source: <url>
            
            Published Time: <time>
            
            Warning: <warning> (optional)
            
            Markdown Content:
            <markdown content>
        
        Args:
            text: Raw response text from Jina API
            
        Returns:
            Dictionary with title, content, url_source, published_time
        """
        result: dict[str, str] = {
            "title": "",
            "content": "",
            "url_source": "",
            "published_time": ""
        }
        
        if not text or not text.strip():
            return result
        
        # Extract Title
        title_match = re.search(r'^Title:\s*(.+?)(?:\n|$)', text, re.MULTILINE)
        if title_match:
            result["title"] = title_match.group(1).strip()
        
        # Extract URL Source
        url_match = re.search(r'^URL Source:\s*(.+?)(?:\n|$)', text, re.MULTILINE)
        if url_match:
            result["url_source"] = url_match.group(1).strip()
        
        # Extract Published Time
        time_match = re.search(r'^Published Time:\s*(.+?)(?:\n|$)', text, re.MULTILINE)
        if time_match:
            result["published_time"] = time_match.group(1).strip()
        
        # Extract Markdown Content (everything after "Markdown Content:")
        content_match = re.search(r'Markdown Content:\s*\n(.*)', text, re.DOTALL)
        if content_match:
            result["content"] = content_match.group(1).strip()
        else:
            # Fallback: if no "Markdown Content:" marker, try to extract content
            # by removing known header fields
            lines = text.split('\n')
            content_lines = []
            in_content = False
            
            for line in lines:
                if in_content:
                    content_lines.append(line)
                elif line.strip() == '':
                    continue
                elif line.startswith('Markdown Content:'):
                    in_content = True
                    # Get content after the marker on same line if any
                    after_marker = line.split('Markdown Content:', 1)[1].strip()
                    if after_marker:
                        content_lines.append(after_marker)
            
            if content_lines:
                result["content"] = '\n'.join(content_lines).strip()
            else:
                # Last resort: return everything after the first few lines
                result["content"] = text.strip()
        
        return result
    
    async def fetch(self, url: str, **kwargs: Any) -> Content:
        """Fetch content using Jina Reader API.
        
        Args:
            url: URL to fetch
            **kwargs: Additional options
            
        Returns:
            Content dataclass with fetched data
            
        Raises:
            CrawlerError: If fetching fails (blocked, rate limited, network error)
        """
        jina_url = f"{self.BASE_URL}{url}"
        
        try:
            client = await self._get_client()
            response = await client.get(jina_url)
            
            # Handle specific error codes
            if response.status_code == 403:
                raise CrawlerError(
                    f"Access blocked for {url}: {response.text}",
                    is_blocked=True,
                    is_retryable=True  # Try Puppeteer as fallback
                )
            elif response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 60))
                raise CrawlerError(
                    f"Rate limited for {url}",
                    is_blocked=True,
                    retry_after=retry_after,
                    is_retryable=True  # Try Puppeteer as fallback
                )
            elif response.status_code >= 400:
                raise CrawlerError(
                    f"HTTP error {response.status_code} for {url}: {response.text}",
                    is_retryable=True  # Might work with Puppeteer
                )
            
            response.raise_for_status()
            
            # Parse text response from Jina API
            raw_text = response.text
            parsed = self._parse_jina_response(raw_text)
            
            # Extract content
            content_text = parsed.get("content", "")
            title = parsed.get("title", "")
            
            if not content_text:
                raise CrawlerError(
                    f"Empty content received from Jina API for {url}",
                    is_blocked=False
                )
            
            # Calculate word count
            word_count = len(content_text.split()) if content_text else 0
            
            return Content(
                url=url,
                title=title,
                content=content_text,
                engine_used="jina",
                word_count=word_count,
                timestamp=datetime.now(),
                success=True
            )
            
        except httpx.TimeoutException as e:
            raise CrawlerError(f"Timeout fetching {url}: {str(e)}", is_retryable=True)
        except httpx.NetworkError as e:
            raise CrawlerError(f"Network error fetching {url}: {str(e)}", is_retryable=True)
        except httpx.HTTPStatusError as e:
            raise CrawlerError(f"HTTP error fetching {url}: {str(e)}", is_retryable=True)
        except CrawlerError:
            raise
        except Exception as e:
            raise CrawlerError(f"Unexpected error fetching {url}: {str(e)}")
    
    async def health_check(self) -> bool:
        """Check Jina API availability.
        
        Returns:
            True if API is accessible
        """
        try:
            client = await self._get_client()
            response = await client.head("https://r.jina.ai/")
            return response.status_code < 500
        except Exception:
            return False
    
    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
