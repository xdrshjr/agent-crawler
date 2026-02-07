"""Markdown output writer with metadata frontmatter.

Writes crawl results to markdown files with YAML frontmatter containing
metadata like title, URL, timestamp, engine used, and summary info.
"""

import re
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from urllib.parse import urlparse

from agent_crawler.crawler.base import Content


class WriterError(Exception):
    """Error writing output file."""
    pass


def sanitize_filename(name: str) -> str:
    """Sanitize a string to be a valid filename.
    
    Args:
        name: Input string
        
    Returns:
        Sanitized filename-safe string
    """
    name = re.sub(r'[<>"/\\|?*\n\r\t:]', '-', name)
    name = name.lstrip('.')
    name = re.sub(r'-+', '-', name)
    name = name.strip('-')
    return name.lower()


def generate_filename(
    crawl_result: Dict[str, Any],
    include_timestamp: bool = True,
    max_length: int = 100
) -> str:
    """Generate filename from crawl result.
    
    Args:
        crawl_result: Dictionary with 'title' and 'url' keys
        include_timestamp: Whether to include timestamp prefix
        max_length: Maximum filename length
        
    Returns:
        Generated filename with .md extension
    """
    title = crawl_result.get('title', '')
    url = crawl_result.get('url', '')
    
    if title:
        base = sanitize_filename(title)
    else:
        parsed = urlparse(url)
        path = parsed.path.strip('/')
        if path:
            base = sanitize_filename(path.split('/')[-1])
        else:
            base = sanitize_filename(parsed.hostname or 'page')
    
    if len(base) > max_length - 20:
        base = base[:max_length - 20].rsplit('-', 1)[0]
    
    if include_timestamp:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{base}_{timestamp}.md"
    else:
        filename = f"{base}.md"
    
    return filename


def format_markdown_content(content: str) -> str:
    """Format content for markdown output.
    
    Args:
        content: Raw content
        
    Returns:
        Formatted markdown content
    """
    content = content.replace('\r\n', '\n')
    content = content.replace('\r', '\n')
    content = re.sub(r'\n{4,}', '\n\n\n', content)
    return content.strip()


class MarkdownWriter:
    """Write crawl results to markdown files with metadata headers."""
    
    def __init__(self, output_dir: str = "./output") -> None:
        """Initialize markdown writer.
        
        Args:
            output_dir: Directory to write output files
            
        Raises:
            WriterError: If output directory cannot be created
        """
        self.output_dir = Path(output_dir).expanduser()
        
        try:
            os.makedirs(self.output_dir, exist_ok=True)
        except OSError as e:
            raise WriterError(f"Cannot create output directory: {e}")
    
    def _generate_frontmatter(
        self,
        crawl_result: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Generate YAML frontmatter metadata.
        
        Args:
            crawl_result: Crawl result dictionary
            metadata: Additional metadata to include
            
        Returns:
            YAML frontmatter string
        """
        lines = ["---"]
        
        if 'url' in crawl_result:
            lines.append(f"url: {crawl_result['url']}")
        if 'title' in crawl_result:
            lines.append(f"title: {crawl_result['title']}")
        
        if metadata:
            for key, value in metadata.items():
                if isinstance(value, list):
                    lines.append(f"{key}:")
                    for item in value:
                        lines.append(f"  - {item}")
                elif isinstance(value, datetime):
                    lines.append(f"{key}: {value.isoformat()}")
                else:
                    lines.append(f"{key}: {value}")
        
        lines.append("---")
        return "\n".join(lines)
    
    def write(
        self,
        crawl_result: Dict[str, Any],
        summary: str = "",
        metadata: Optional[Dict[str, Any]] = None,
        filename: Optional[str] = None
    ) -> Path:
        """Write crawl result to markdown file.
        
        Args:
            crawl_result: Dictionary with crawl result data
            summary: Optional summary to include
            metadata: Optional metadata dictionary
            filename: Optional specific filename
            
        Returns:
            Path to written file
            
        Raises:
            WriterError: If file cannot be written
        """
        if not filename:
            filename = generate_filename(crawl_result)
        
        if not filename.endswith('.md'):
            filename += '.md'
        
        filepath = self.output_dir / filename
        
        counter = 1
        original_stem = filepath.stem
        while filepath.exists():
            filepath = self.output_dir / f"{original_stem}_{counter}.md"
            counter += 1
        
        parts = []
        parts.append(self._generate_frontmatter(crawl_result, metadata))
        
        title = crawl_result.get('title', 'Untitled')
        parts.append("")
        parts.append(f"# {title}")
        
        if summary:
            parts.append("")
            parts.append("## Summary")
            parts.append("")
            parts.append(summary)
            parts.append("")
            parts.append("---")
        
        content = crawl_result.get('content', '')
        if content:
            parts.append("")
            parts.append("## Original Content")
            parts.append("")
            parts.append(format_markdown_content(content))
        
        document = "\n".join(parts)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(document)
        except PermissionError as e:
            raise WriterError(f"Permission denied writing file: {e}")
        except IOError as e:
            raise WriterError(f"IO error writing file: {e}")
        
        return filepath
    
    def write_batch(self, results: List[Dict[str, Any]]) -> List[Path]:
        """Write multiple crawl results to files.
        
        Args:
            results: List of crawl result dictionaries
            
        Returns:
            List of paths to written files
        """
        paths = []
        for result in results:
            path = self.write(result)
            paths.append(path)
        return paths


class OutputWriter:
    """Write Content objects to markdown files.
    
    Higher-level wrapper around MarkdownWriter for Content dataclass.
    """
    
    def __init__(
        self,
        output_dir: str = "~/agent_crawler-output",
        filename_template: str = "{slug}_{timestamp}.md"
    ) -> None:
        """Initialize output writer.
        
        Args:
            output_dir: Directory to write output files
            filename_template: Template for generating filenames
        """
        self.output_dir = Path(output_dir).expanduser()
        self.filename_template = filename_template
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def _generate_slug(self, content: Content) -> str:
        """Generate URL-friendly slug from content.
        
        Args:
            content: Crawled content
            
        Returns:
            URL-friendly slug
        """
        if content.title:
            slug = content.title.lower()
        else:
            parsed = urlparse(content.url)
            path = parsed.path.strip('/')
            if path:
                slug = path.split('/')[-1].rsplit('.', 1)[0]
            else:
                slug = parsed.hostname or 'page'
        
        slug = re.sub(r'[^a-zA-Z0-9\u4e00-\u9fff]+', '-', slug)
        slug = slug.strip('-')
        
        if len(slug) > 50:
            slug = slug[:50].rsplit('-', 1)[0]
        
        return slug or 'page'
    
    def _generate_filename(self, content: Content) -> str:
        """Generate filename from content using template.
        
        Args:
            content: Crawled content
            
        Returns:
            Generated filename
        """
        slug = self._generate_slug(content)
        now = datetime.now()
        timestamp = now.strftime("%Y%m%d_%H%M%S")
        date = now.strftime("%Y-%m-%d")
        
        filename = self.filename_template.format(
            slug=slug,
            timestamp=timestamp,
            date=date
        )
        
        if not filename.endswith('.md'):
            filename += '.md'
        
        return filename
    
    def _generate_frontmatter(
        self,
        content: Content,
        summary_level: str,
        llm_provider: str
    ) -> str:
        """Generate YAML frontmatter for Content object.
        
        Args:
            content: Crawled content
            summary_level: Summary level used
            llm_provider: LLM provider name
            
        Returns:
            YAML frontmatter string
        """
        lines = [
            "---",
            f"title: {content.title or 'Untitled'}",
            f"url: {content.url}",
            f"crawled_at: {content.timestamp.isoformat()}",
            f"engine: {content.engine_used}",
            f"summary_level: {summary_level}",
            f"word_count: {content.word_count}",
            f"llm_provider: {llm_provider}",
            "---"
        ]
        return "\n".join(lines)
    
    async def write(
        self,
        content: Content,
        summary: str = "",
        summary_level: str = "raw",
        llm_provider: str = "none"
    ) -> Path:
        """Write Content object to markdown file.
        
        Args:
            content: Crawled content from CrawlerEngine
            summary: Generated summary text
            summary_level: Summary level used
            llm_provider: LLM provider name
            
        Returns:
            Path to written file
            
        Raises:
            WriterError: If file cannot be written
        """
        filename = self._generate_filename(content)
        filepath = self.output_dir / filename
        
        counter = 1
        original_filepath = filepath
        while filepath.exists():
            stem = original_filepath.stem
            filepath = self.output_dir / f"{stem}_{counter}.md"
            counter += 1
        
        parts = []
        parts.append(self._generate_frontmatter(content, summary_level, llm_provider))
        parts.append("")
        parts.append(f"# {content.title or 'Untitled'}")
        
        if summary_level != "raw" and summary:
            parts.append("")
            parts.append("## Summary")
            parts.append("")
            parts.append(summary)
            parts.append("")
            parts.append("---")
        
        parts.append("")
        parts.append("## Original Content")
        parts.append("")
        parts.append(content.content)
        
        document = "\n".join(parts)
        
        try:
            filepath.write_text(document, encoding='utf-8')
        except PermissionError as e:
            raise WriterError(f"Permission denied writing file: {e}")
        except IOError as e:
            raise WriterError(f"IO error writing file: {e}")
        
        return filepath
    
    def write_sync(
        self,
        content: Content,
        summary: str = "",
        summary_level: str = "raw",
        llm_provider: str = "none"
    ) -> Path:
        """Synchronous version of write.
        
        Args:
            content: Crawled content
            summary: Generated summary
            summary_level: Summary level
            llm_provider: LLM provider
            
        Returns:
            Path to written file
        """
        import asyncio
        return asyncio.run(self.write(content, summary, summary_level, llm_provider))
