#!/usr/bin/env python3
"""
Agent Crawler Skill Entry Point

Usage:
    python scripts/crawl.py https://example.com
    python scripts/crawl.py https://example.com --summary brief
    python scripts/crawl.py https://example.com --engine puppeteer --summary detailed
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for development mode
src_path = Path(__file__).parent.parent / "src"
if src_path.exists():
    sys.path.insert(0, str(src_path))

from agent_crawler.cli import main

if __name__ == "__main__":
    main()
