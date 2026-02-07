"""Agent Crawler - AI-Native Web Crawler with Smart Fallback & Summarization.

This module provides a simplified API for AI agents to crawl web pages.

Example:
    >>> import asyncio
    >>> from agent_crawler import CrawlerEngine, Summarizer
    >>> 
    >>> async def main():
    ...     engine = CrawlerEngine()
    ...     content = await engine.fetch("https://example.com")
    ...     print(content.title)
    >>> 
    >>> asyncio.run(main())
"""

from agent_crawler.crawler.engine import CrawlerEngine
from agent_crawler.crawler.base import Content, CrawlerError
from agent_crawler.llm.summarizer import Summarizer
from agent_crawler.config import ConfigData, load_config
from agent_crawler.__version__ import __version__

__all__ = [
    "CrawlerEngine",
    "Summarizer", 
    "Content",
    "CrawlerError",
    "ConfigData",
    "load_config",
    "__version__",
]
