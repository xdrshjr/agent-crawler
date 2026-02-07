<p align="center">
  <img src="logo.png" alt="Agent Crawler Logo" width="300">
</p>

# Agent Crawler

> **AI-Native Web Crawler with Smart Fallback & Summarization**
>
> Turn any URL into clean, structured, AI-ready markdown with automatic engine fallback and optional AI summarization.

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 🚀 Quick Start

```bash
# Install
pip install agent-crawler

# Set API key for AI summarization
export OPENAI_API_KEY="sk-..."

# Crawl and summarize
agent-crawl https://example.com
```

---

## ✨ What Makes It Different

| Traditional Crawlers | Agent Crawler |
|---------------------|---------------|
| Returns raw HTML | **Returns clean Markdown + AI summary** |
| Single engine | **Auto fallback: Jina → Puppeteer** |
| Developer-focused | **Built for AI Agents** |
| Manual configuration | **Zero-config, auto-discovery** |

---

## 🎯 Perfect For

- **AI Agents** - Claude, GPT-4, AutoGPT that need to read web content
- **Research Automation** - Batch crawl and summarize documentation
- **Content Pipelines** - Extract clean text for RAG, training, analysis
- **Knowledge Base Building** - Convert websites to structured markdown

---

## 📦 Installation

```bash
# Basic install
pip install agent-crawler

# With all optional dependencies
pip install agent-crawler[all]

# From source
git clone https://github.com/yourusername/agent-crawler.git
cd agent-crawler
pip install -e ".[all]"
```

---

## 🔧 Configuration

### Environment Variables

```bash
# Required for AI summarization (pick one)
export OPENAI_API_KEY="sk-..."           # OpenAI GPT
export ANTHROPIC_API_KEY="sk-ant-..."    # Claude

# Optional: Custom OpenAI-compatible API
export OPENAI_BASE_URL="https://api.moonshot.cn/v1"
export OPENAI_MODEL="kimi-k2-turbo-preview"

# Optional: Higher rate limits
export JINA_API_KEY="..."
```

### Config File

```bash
# Create default config
agent-crawl config init

# Edit ~/.config/agent-crawler/config.yaml
```

```yaml
llm:
  provider: openai
  openai:
    model: gpt-4o-mini

crawler:
  default_engine: auto
  
output:
  directory: ~/webcrawler-output
```

---

## 🎮 Usage

### CLI

```bash
# Basic crawl with medium summary
agent-crawl https://example.com

# Brief summary (1-2 sentences)
agent-crawl https://example.com --summary brief

# Detailed analysis
agent-crawl https://example.com --summary detailed

# Raw content, no summarization
agent-crawl https://example.com --summary raw

# Force specific engine
agent-crawl https://example.com --engine puppeteer

# Use Claude for summarization
agent-crawl https://example.com --provider claude
```

### Skill Script (for Agents)

For direct use without installation:

```bash
# Using the Python script directly
python scripts/crawl.py https://example.com

# With options
python scripts/crawl.py https://example.com --summary brief --output result.md

# Initialize config
python scripts/crawl.py --init-config
```

### Python API

#### Simple API (Recommended)

```python
import asyncio
from agent_crawler import crawl

async def main():
    # Simple crawl
    result = await crawl("https://example.com")
    print(result.markdown)
    
    # With summary
    result = await crawl("https://example.com", summary="brief")
    print(result.summary)

asyncio.run(main())
```

#### Synchronous API

```python
from agent_crawler import crawl_sync

# No async needed
result = crawl_sync("https://example.com", summary="brief")
print(result.markdown)
```

#### Advanced API

```python
import asyncio
from agent_crawler import CrawlerEngine, Summarizer

async def main():
    # Initialize
    engine = CrawlerEngine()
    summarizer = Summarizer(provider="openai")
    
    # Crawl
    content = await engine.fetch("https://example.com")
    print(f"Title: {content.title}")
    print(f"Words: {content.word_count}")
    
    # Summarize
    summary = await summarizer.summarize(
        content.content, 
        level="medium"  # raw | brief | medium | detailed
    )
    print(summary)

asyncio.run(main())
```

### Batch Processing

```python
import asyncio
from agent_crawler import CrawlerEngine

async def batch_crawl(urls):
    engine = CrawlerEngine()
    results = await asyncio.gather(*[
        engine.fetch(url) for url in urls
    ])
    return [r for r in results if r.success]

urls = ["https://a.com", "https://b.com", "https://c.com"]
contents = asyncio.run(batch_crawl(urls))
```

---

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   URL Input     │────▶│  CrawlerEngine  │────▶│  Jina Reader    │
└─────────────────┘     │  (Auto Dispatch)│     │  (Fast Path)    │
                        └────────┬────────┘     └─────────────────┘
                                 │                        │
                                 ▼                        ▼
                        ┌─────────────────┐     ┌─────────────────┐
                        │  ContentResult  │◀────│ Puppeteer       │
                        │  (Markdown)     │     │ (JS Fallback)   │
                        └────────┬────────┘     └─────────────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │  Summarizer     │
                        │  (OpenAI/Claude)│
                        └────────┬────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │  Markdown File  │
                        │  with Metadata  │
                        └─────────────────┘
```

### Dual-Engine Strategy

| Engine | Best For | Fallback When |
|--------|----------|---------------|
| **Jina Reader** | Static sites, speed | JS-heavy, blocked |
| **Puppeteer** | SPA, dynamic content | Jina fails |

---

## 📝 Output Format

```markdown
---
title: "Page Title"
url: "https://example.com"
crawled_at: "2024-01-15T10:30:00Z"
engine: "jina"
word_count: 1250
summary_level: "medium"
llm_provider: "openai"
---

# Page Title

## Summary

Brief summary content here...

## Original Content

Full markdown content here...
```

---

## 🧪 Testing

```bash
# Run all tests
pytest

# With coverage
pytest --cov=agent_crawler

# Specific test file
pytest tests/test_crawler.py
```

---

## 🛠️ Development

```bash
# Clone repo
git clone https://github.com/yourusername/agent-crawler.git
cd agent-crawler

# Install dev dependencies
pip install -e ".[dev]"

# Run linting
ruff check src/

# Run type checking
mypy src/
```

---

## 🎯 Use Cases

### 1. AI Agent Integration

```python
# For Claude, GPT-4, AutoGPT
from agent_crawler import CrawlerEngine

async def get_page_content(url):
    """Tool for AI agents to read web pages"""
    engine = CrawlerEngine()
    content = await engine.fetch(url)
    return {
        "title": content.title,
        "content": content.content,
        "summary": content.summary
    }
```

### 2. Documentation Scraping

```bash
# Build knowledge base from docs
for url in $(cat docs-urls.txt); do
  agent-crawl "$url" --summary medium --output-dir ./kb
done
```

### 3. Research Pipeline

```python
# Academic paper extraction
urls = [...]  # List of paper URLs
contents = await batch_crawl(urls)
summaries = [await summarize(c.content, "brief") for c in contents]
```

---

## 🔗 Integration

### OpenClaw Skill

This project is designed as an [OpenClaw Skill](https://docs.openclaw.ai). 

Agents can discover and use it via:
- **Keywords**: `agent web crawler`, `url to markdown`, `ai crawler`
- **Skill File**: See `SKILL.md`

### Claude Code

For Claude Code users, see `CLAUDE.md` for integration patterns.

---

## 📊 Comparison

| Feature | Agent Crawler | Scrapy | Playwright | Jina Reader |
|---------|--------------|--------|------------|-------------|
| AI Summarization | ✅ Built-in | ❌ | ❌ | ❌ |
| Auto Fallback | ✅ | ❌ | ❌ | ❌ |
| Markdown Output | ✅ Native | ⚠️ Custom | ⚠️ Custom | ✅ |
| JS Rendering | ✅ Fallback | ⚠️ Middleware | ✅ | ❌ |
| Agent-Ready | ✅ | ⚠️ | ⚠️ | ⚠️ |

---

## 🤝 Contributing

Contributions welcome! Please read our [Contributing Guide](CONTRIBUTING.md).

### Areas for Contribution

- [ ] Additional crawler engines (Firecrawl, etc.)
- [ ] More LLM providers (Cohere, Mistral, etc.)
- [ ] Batch processing optimizations
- [ ] Plugin system for custom parsers
- [ ] Web UI for non-technical users

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file.

---

## 🙏 Acknowledgments

- [Jina AI](https://jina.ai/) for the excellent Reader API
- [Playwright](https://playwright.dev/) for browser automation
- [OpenAI](https://openai.com/) and [Anthropic](https://www.anthropic.com/) for LLM APIs

---

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/agent-crawler/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/agent-crawler/discussions)

---

<p align="center">
  <strong>Built for AI Agents, by AI Agents 🤖</strong>
</p>
