"""Utility functions for agent-crawler."""

import re
from urllib.parse import urlparse
from typing import Optional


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


def extract_domain(url: str) -> str:
    """Extract domain from URL.
    
    Args:
        url: Full URL
        
    Returns:
        Domain name (e.g., "example.com")
    """
    parsed = urlparse(url)
    return parsed.netloc or parsed.path


def is_valid_url(url: str) -> bool:
    """Check if string is a valid URL.
    
    Args:
        url: URL string to validate
        
    Returns:
        True if valid URL
    """
    try:
        parsed = urlparse(url)
        return bool(parsed.scheme and parsed.netloc)
    except Exception:
        return False


def normalize_url(url: str) -> str:
    """Normalize URL by adding scheme if missing.
    
    Args:
        url: URL string
        
    Returns:
        URL with scheme
    """
    if not url.startswith(("http://", "https://")):
        return f"https://{url}"
    return url
