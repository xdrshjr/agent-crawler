# Agent Crawler - Claude Code Skill

> AI-Native Web Crawler with Smart Fallback & Summarization

---

## Quick Reference

```python
# One-liner: Crawl and summarize
from agent_crawler import CrawlerEngine, Summarizer
import asyncio

result = asyncio.run(CrawlerEngine().fetch("https://example.com"))
```

```bash
# CLI quick start
agent-crawl https://example.com                    # Default: medium summary
agent-crawl https://example.com --summary brief    # 1-2 sentences
agent-crawl https://example.com --summary detailed --provider claude
```

---

## For Claude Code Users

### When to Use This Skill

| You want to... | Use this command |
|----------------|------------------|
| Get a webpage's content | `agent-crawl <url>` |
| Research a topic quickly | `agent-crawl <url> --summary brief` |
| Deep dive into documentation | `agent-crawl <url> --summary detailed` |
| Handle JavaScript-heavy sites | `agent-crawl <url> --engine puppeteer` |
| Just get raw markdown | `agent-crawl <url> --summary raw` |

### Natural Language Triggers

Claude Code should suggest this skill when users say things like:
- "Crawl this URL..."
- "Get the content from..."
- "Summarize this webpage..."
- "Convert this page to markdown..."
- "Fetch documentation from..."
- "Extract article content..."

---

## Installation

```bash
# Install the package
pip install agent-crawler

# Or development install
git clone <repo>
cd agent-crawler
pip install -e ".[all]"
```

### Required API Keys

```bash
# Add to your shell profile (~/.zshrc, ~/.bashrc, etc.)
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-..."
```

---

## Usage Patterns

### Pattern 1: Research Assistant

```python
# Fetch and summarize multiple sources for research
from agent_crawler import CrawlerEngine, Summarizer
import asyncio

async def research(urls):
    engine = CrawlerEngine()
    summarizer = Summarizer(provider="claude")
    
    results = []
    for url in urls:
        content = await engine.fetch(url)
        if content.success:
            summary = await summarizer.summarize(
                content.content, 
                level="medium"
            )
            results.append({
                "url": url,
                "title": content.title,
                "summary": summary
            })
    return results
```

### Pattern 2: Documentation Builder

```python
# Build a documentation site from crawled content
from agent_crawler import CrawlerEngine
from pathlib import Path

async def build_docs(urls, output_dir):
    engine = CrawlerEngine()
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    for url in urls:
        content = await engine.fetch(url, engine="auto")
        if content.success:
            # Save raw content (no summarization)
            filename = f"{content.slug}.md"
            (output_path / filename).write_text(content.content)
```

### Pattern 3: Content Pipeline

```python
# Process content through multiple LLM providers
from agent_crawler import CrawlerEngine, Summarizer

async def compare_summaries(url):
    engine = CrawlerEngine()
    content = await engine.fetch(url)
    
    summaries = {}
    for provider in ["openai", "claude"]:
        summarizer = Summarizer(provider=provider)
        summaries[provider] = await summarizer.summarize(
            content.content, 
            level="brief"
        )
    
    return summaries
```

---

## Configuration

### Project-Level Config

Create `.agent-crawler.yaml` in your project root:

```yaml
llm:
  provider: claude  # Default LLM for this project
  
crawler:
  default_engine: auto
  
output:
  directory: ./docs/crawled
  filename_template: "{date}_{slug}.md"
```

### Global Config

```bash
# Initialize global config
agent-crawl config init

# View current config
agent-crawl config show

# Set a value
agent-crawl config set llm.provider openai
```

---

## CLI Reference

### Main Command

```
agent-crawl [OPTIONS] URL

Arguments:
  URL  The URL to crawl (required)

Options:
  --engine [auto|jina|puppeteer]     Crawler engine [default: auto]
  --summary [raw|brief|medium|detailed]  Summary level [default: medium]
  --provider [openai|claude]         LLM provider [default: from config]
  --output-dir PATH                  Output directory
  --config PATH                      Custom config file
  --verbose                          Detailed output
  --version                          Show version
```

### Summary Levels

| Level | Description | Tokens (approx) |
|-------|-------------|-----------------|
| `raw` | Original content, no LLM | Full page |
| `brief` | 1-2 sentence summary | ~50-100 |
| `medium` | Key bullet points (3-5) | ~200-400 |
| `detailed` | Structured, multi-section | ~500-1000 |

### Examples

```bash
# Basic usage
agent-crawl https://docs.python.org/3/tutorial/

# With specific options
agent-crawl https://example.com \
  --engine puppeteer \
  --summary detailed \
  --provider claude \
  --output-dir ./research

# Batch processing (shell)
for url in $(cat urls.txt); do
  agent-crawl "$url" --summary brief
done
```

---

## Python API

### CrawlerEngine

```python
from agent_crawler import CrawlerEngine

# Initialize
engine = CrawlerEngine(default_engine="auto")

# Fetch content
content = await engine.fetch(
    url="https://example.com",
    engine="auto"  # or "jina", "puppeteer"
)

# Check result
if content.success:
    print(content.title)
    print(content.content)  # Markdown
    print(content.word_count)
    print(content.engine_used)  # "jina" or "puppeteer"
```

### Summarizer

```python
from agent_crawler import Summarizer

# Initialize
summarizer = Summarizer(
    provider="openai",  # or "claude"
    api_key="..."  # Optional: uses env var if not provided
)

# Summarize
summary = await summarizer.summarize(
    content=markdown_text,
    level="medium"  # "raw", "brief", "medium", "detailed"
)
```

### OutputWriter

```python
from agent_crawler.output.writer import OutputWriter

writer = OutputWriter(output_dir="./output")

path = await writer.write(
    content=content,
    summary=summary_text,
    summary_level="medium",
    llm_provider="openai"
)
```

---

## Error Handling

### Common Errors

```python
from agent_crawler.crawler.base import CrawlerError
from agent_crawler.llm.summarizer import LLMError

try:
    content = await engine.fetch(url)
except CrawlerError as e:
    if e.is_blocked:
        # Try puppeteer
        content = await engine.fetch(url, engine="puppeteer")
    elif e.is_retryable:
        # Retry with backoff
        pass
except LLMError as e:
    # Fallback to raw content
    content = await engine.fetch(url)
    summary = None
```

---

## Integration Examples

### With LangChain

```python
from langchain.tools import Tool
from agent_crawler import CrawlerEngine, Summarizer

async def crawl_tool(url: str) -> str:
    engine = CrawlerEngine()
    summarizer = Summarizer()
    
    content = await engine.fetch(url)
    summary = await summarizer.summarize(content.content, "medium")
    
    return f"Title: {content.title}\n\nSummary:\n{summary}"

crawl_tool = Tool(
    name="web_crawler",
    func=lambda url: asyncio.run(crawl_tool(url)),
    description="Crawl a URL and return a summary"
)
```

### With FastAPI

```python
from fastapi import FastAPI
from agent_crawler import CrawlerEngine, Summarizer

app = FastAPI()
engine = CrawlerEngine()
summarizer = Summarizer()

@app.get("/crawl")
async def crawl(url: str, summary_level: str = "medium"):
    content = await engine.fetch(url)
    if not content.success:
        return {"error": content.error_message}
    
    summary = None
    if summary_level != "raw":
        summary = await summarizer.summarize(
            content.content, 
            summary_level
        )
    
    return {
        "url": url,
        "title": content.title,
        "content": content.content,
        "summary": summary
    }
```

---

## Development

### Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=agent_crawler

# Specific test file
pytest tests/test_crawler.py
```

### Project Structure

```
agent-crawler/
├── src/agent_crawler/
│   ├── __init__.py          # Public API exports
│   ├── cli.py               # Typer CLI
│   ├── config.py            # Configuration management
│   ├── crawler/             # Crawler engines
│   │   ├── engine.py        # Main dispatcher
│   │   ├── jina.py          # Jina Reader
│   │   └── puppeteer.py     # Playwright/Puppeteer
│   ├── llm/                 # LLM integrations
│   │   ├── summarizer.py    # Main interface
│   │   ├── openai.py        # OpenAI client
│   │   └── claude.py        # Anthropic client
│   └── output/              # Output handling
│       └── writer.py        # Markdown writer
├── tests/                   # Test suite
├── SKILL.md                 # OpenClaw documentation
├── CLAUDE.md                # This file
└── .cursorrules             # Claude Code rules
```

---

## Best Practices

1. **Use `auto` engine** - Let the skill choose the best approach
2. **Set API keys early** - Configure once, use everywhere
3. **Handle errors gracefully** - Content might be blocked or fail
4. **Use appropriate summary levels** - Brief for quick scans, detailed for deep dives
5. **Cache when possible** - Don't re-crawl unchanged content
6. **Respect rate limits** - Add delays for batch operations

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "No module named agent_crawler" | Run `pip install -e ".[all]"` from project root |
| "API key not found" | Set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` env var |
| "Site blocks crawlers" | Use `--engine puppeteer` |
| "Slow performance" | Use `--engine jina` for static sites |
| "Output directory not found" | Create it first or use `--output-dir` with existing path |

---

## Resources

- **Repository:** https://github.com/example/agent-crawler
- **Issues:** https://github.com/example/agent-crawler/issues
- **Documentation:** See SKILL.md for OpenClaw integration
