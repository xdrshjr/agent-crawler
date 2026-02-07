"""Base crawler interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Any, Optional


class CrawlerError(Exception):
    """Exception raised for crawler-related errors.

    Attributes:
        message: Error description
        is_blocked: Whether the error is due to being blocked (403, etc.)
        retry_after: Seconds to wait before retrying (for rate limits)
        is_retryable: Whether this error might succeed with a different engine/method
    """

    def __init__(
        self,
        message: str,
        is_blocked: bool = False,
        retry_after: int = None,
        is_retryable: bool = True
    ):
        super().__init__(message)
        self.is_blocked = is_blocked
        self.retry_after = retry_after
        self.is_retryable = is_retryable


@dataclass
class Content:
    """
    Unified content dataclass representing crawled web page data.
    
    This is the core data structure passed between crawler and LLM modules.
    
    Attributes:
        url: The source URL that was crawled
        title: Page title extracted from content
        content: The main content in markdown format
        engine_used: Which crawler engine produced this result ("jina" or "puppeteer")
        word_count: Number of words in the content
        timestamp: When the content was fetched
        success: Whether the crawl was successful
        error_message: Error description if success is False
    """
    url: str
    title: str
    content: str
    engine_used: str
    word_count: int
    timestamp: datetime
    success: bool
    error_message: Optional[str] = None
    
    @property
    def slug(self) -> str:
        """Generate URL-friendly slug from title."""
        import re
        if not self.title:
            return "untitled"
        # Convert to lowercase, replace non-alphanumeric with hyphens
        slug = re.sub(r'[^\w\s-]', '', self.title.lower())
        slug = re.sub(r'[-\s]+', '-', slug).strip('-')
        return slug[:50]  # Limit length


class BaseCrawler(ABC):
    """Abstract base class for crawlers."""
    
    @abstractmethod
    async def fetch(self, url: str, **kwargs: Any) -> Content:
        """Fetch content from a URL.
        
        Args:
            url: URL to fetch
            **kwargs: Additional crawler options
            
        Returns:
            Content dataclass with fetched data
            
        Raises:
            CrawlerError: If fetching fails
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the crawler is available.
        
        Returns:
            True if crawler is healthy, False otherwise
        """
        pass
    
    async def close(self) -> None:
        """Clean up resources. Override if needed."""
        pass
