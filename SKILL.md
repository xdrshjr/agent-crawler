# Skill: Agent Crawler

## Identity

**Name:** agent-crawler  
**Version:** 0.2.0  
**One-liner:** AI-Native Web Crawler with Smart Fallback & Summarization  

### Keywords

Let agents discover this skill:
- `agent web crawler` - For AI agents that need to crawl web pages
- `url to markdown` - Convert any URL to clean markdown
- `ai crawler` - AI-powered web crawling with summarization
- `web page summarizer` - Extract and summarize web content
- `jina reader alternative` - Smart fallback beyond Jina Reader
- `puppeteer crawling` - JavaScript-heavy site crawling

---

## Quick Start

### 1. Install the Skill

```bash
# Via pip (when published)
pip install agent-crawler

# Or from source
git clone <repository>
cd agent-crawler
pip install -e ".[all]"
```

### 2. Environment Setup

```bash
export OPENAI_API_KEY=sk-...          # For OpenAI summaries
export ANTHROPIC_API_KEY=sk-ant-...   # For Claude summaries
# Optional: export JINA_API_KEY=...   # For higher Jina rate limits
```

### 3. Run via OpenClaw

```bash
# Basic crawl + summarize
agent-crawl https://example.com

# With specific options
agent-crawl https://example.com --engine auto --summary detailed --provider claude

# Skip summarization, just get markdown
agent-crawl https://example.com --summary raw
```

---

## Capabilities

### What This Skill Does

1. **Smart Web Crawling**
   - Automatically selects the best crawling engine
   - Jina Reader (fast, free) for static sites
   - Puppeteer fallback for JavaScript-heavy or protected sites

2. **AI-Powered Summarization**
   - Four levels: `raw` | `brief` | `medium` | `detailed`
   - Multi-provider: OpenAI GPT-4, Anthropic Claude
   - Intelligent content chunking for long pages

3. **Clean Markdown Output**
   - Structured markdown with metadata headers
   - YAML frontmatter with crawl info
   - Auto-generated filenames from titles

4. **Agent-Friendly API**
   - Simple CLI for quick tasks
   - Python async API for integration
   - Rich error messages with suggestions

### When to Use

| Scenario | Recommendation |
|----------|----------------|
| Quick research | `agent-crawl <url> --summary brief` |
| Documentation gathering | `agent-crawl <url> --summary medium` |
| Deep content analysis | `agent-crawl <url> --summary detailed --provider claude` |
| JavaScript-heavy sites | `agent-crawl <url> --engine puppeteer` |
| Batch processing | Use Python API with `asyncio.gather()` |

---

## Scripts (Entry Points)

### Primary Script

**`scripts/crawl`** - Main crawling script

```yaml
script: crawl
command: agent-crawl
description: Crawl a URL and generate AI summary
args:
  - name: url
    type: string
    required: true
    description: The URL to crawl
  - name: --engine
    type: choice
    choices: [auto, jina, puppeteer]
    default: auto
    description: Crawling engine to use
  - name: --summary
    type: choice  
    choices: [raw, brief, medium, detailed]
    default: medium
    description: Summary detail level
  - name: --provider
    type: choice
    choices: [openai, claude]
    default: openai
    description: LLM provider for summarization
  - name: --output-dir
    type: path
    default: ~/webcrawler-output
    description: Where to save markdown files
  - name: --verbose
    type: flag
    description: Show detailed progress
```

### Configuration Script

**`scripts/config`** - Manage skill configuration

```yaml
script: config
command: agent-crawl config
description: View or modify configuration
subcommands:
  - name: init
    description: Create default config file
  - name: show
    description: Display current configuration
  - name: get <key>
    description: Get a config value (dot notation)
  - name: set <key> <value>
    description: Set a config value
```

### Quick Crawl (Alias)

**`scripts/q`** - Quick crawl with brief summary

```bash
# Equivalent to: agent-crawl <url> --summary brief
agent-q https://example.com
```

### Raw Crawl (Alias)

**`scripts/raw`** - Get raw markdown without summarization

```bash
# Equivalent to: agent-crawl <url> --summary raw
agent-raw https://example.com
```

---

## Python API

### Basic Usage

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
        level="medium"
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
    
    # Crawl all URLs concurrently
    results = await asyncio.gather(*[
        engine.fetch(url) for url in urls
    ])
    
    return [r for r in results if r.success]

urls = [
    "https://example.com/page1",
    "https://example.com/page2",
    "https://example.com/page3",
]
contents = asyncio.run(batch_crawl(urls))
```

### Advanced Configuration

```python
from agent_crawler import CrawlerEngine, Summarizer
from agent_crawler.config import ConfigData

# Load custom config
config = ConfigData.from_file("custom-config.yaml")

# Initialize with config
engine = CrawlerEngine(default_engine=config.default_engine)
summarizer = Summarizer(
    provider=config.llm_provider,
    api_key=config.get_api_key()
)
```

---

## Configuration

### Config File Location

- **Default:** `~/.config/agent-crawler/config.yaml`
- **Custom:** Set via `--config` flag

### Example Config

```yaml
# ~/.config/agent-crawler/config.yaml
llm:
  provider: openai
  openai:
    model: gpt-4o-mini
    api_key: ${OPENAI_API_KEY}
  claude:
    model: claude-3-haiku-20240307
    api_key: ${ANTHROPIC_API_KEY}

crawler:
  default_engine: auto
  max_retries: 3
  request_timeout: 30
  jina:
    api_key: ${JINA_API_KEY}  # Optional

output:
  directory: ~/webcrawler-output
  filename_template: "{date}_{title}.md"
  include_metadata: true
```

### Environment Variables

| Variable | Purpose | Required |
|----------|---------|----------|
| `OPENAI_API_KEY` | OpenAI API access | For OpenAI summaries |
| `ANTHROPIC_API_KEY` | Claude API access | For Claude summaries |
| `JINA_API_KEY` | Higher rate limits | Optional |
| `AGENT_CRAWLER_CONFIG` | Custom config path | Optional |

---

## Output Format

### Markdown Structure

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

### Filename Pattern

Default: `{date}_{sanitized_title}.md`

Examples:
- `2024-01-15_Introduction_to_Rust.md`
- `2024-01-15_API_Documentation.md`

---

## Dependencies

### Required
- Python >= 3.9
- httpx >= 0.25.0
- typer >= 0.9.0
- rich >= 13.0.0
- pydantic >= 2.0.0

### Optional
- `openai` - For OpenAI GPT summarization
- `anthropic` - For Claude summarization  
- `playwright` - For Puppeteer fallback crawling

---

## Error Handling

### Common Errors & Solutions

| Error | Cause | Solution |
|-------|-------|----------|
| `CrawlerError: Site blocked` | Anti-bot protection | Use `--engine puppeteer` |
| `LLMError: API key missing` | No API key configured | Set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` |
| `TimeoutError` | Slow page | Increase timeout in config |
| `RateLimitError` | Too many requests | Add `JINA_API_KEY` or add delays |

---

## Architecture

```
┌─────────────────┐
│   CLI / API     │  agent-crawl command or Python import
└────────┬────────┘
         ▼
┌─────────────────┐
│  CrawlerEngine  │  Auto-dispatch with fallback logic
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌──────────┐
│  Jina  │ │Puppeteer │  Fast path vs JS-capable fallback
│Reader  │ │Crawler   │
└───┬────┘ └────┬─────┘
    └─────┬─────┘
          ▼
┌─────────────────┐
│ ContentResult   │  Normalized content + metadata
└────────┬────────┘
         ▼
┌─────────────────┐
│   Summarizer    │  4-level summary generation
└────────┬────────┘
         ▼
┌─────────────────┐
│ MarkdownWriter  │  Structured output with YAML frontmatter
└─────────────────┘
```

---

## References

- **Jina Reader:** https://r.jina.ai/ - Fast extraction API
- **Playwright:** https://playwright.dev/ - Browser automation
- **OpenAI API:** https://platform.openai.com/
- **Anthropic API:** https://console.anthropic.com/

---

## Changelog

### v0.2.0 (2024-02)
- ✨ Skill-ified for OpenClaw and Claude Code dual compatibility
- ✨ Renamed from `webcrawler-ai` to `agent-crawler`
- ✨ Added `.cursorrules` for Claude Code
- ✨ Enhanced documentation for agent discovery

### v0.1.0 (2024-01)
- 🎉 Initial release
- ✨ Dual-engine crawling (Jina + Puppeteer)
- ✨ Multi-provider LLM support (OpenAI + Claude)
- ✨ Four-level summarization

---

## License

MIT License - See LICENSE file
