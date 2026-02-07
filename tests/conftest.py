"""
Shared fixtures and configuration for all tests.

This file is automatically discovered by pytest and makes fixtures
available to all test files.
"""

import pytest
from datetime import datetime
from unittest.mock import MagicMock


# ============================================================================
# Error Class Fixtures
# ============================================================================

@pytest.fixture
def mock_crawler_error():
    """Provide CrawlerError class for testing."""
    from agent_crawler.crawler.base import CrawlerError
    return CrawlerError


@pytest.fixture
def mock_llm_error():
    """Provide LLMError class for testing."""
    from agent_crawler.llm.base import LLMError
    return LLMError


# ============================================================================
# Test Configuration
# ============================================================================

def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "slow: marks tests as slow")
    config.addinivalue_line("markers", "integration: marks tests as integration tests")
    config.addinivalue_line("markers", "unit: marks tests as unit tests")


# ============================================================================
# Shared Fixtures
# ============================================================================

@pytest.fixture
def sample_url():
    """Provide a sample URL for testing."""
    return "https://example.com/article/test-page"


@pytest.fixture
def sample_html_content():
    """Provide sample HTML content for testing."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>Test Article Title</title>
        <meta name="description" content="A test article description">
        <meta name="author" content="Test Author">
    </head>
    <body>
        <article>
            <header>
                <h1>Test Article Title</h1>
                <time datetime="2024-01-15">January 15, 2024</time>
            </header>
            
            <div class="content">
                <p>This is the first paragraph of the article.
                It contains important information about the topic.</p>
                
                <p>This is the second paragraph with more details.
                Here we discuss various aspects of the subject matter.</p>
                
                <h2>Section Heading</h2>
                
                <p>Content under the section heading.
                This provides additional context and information.</p>
            </div>
            
            <footer>
                <p>Written by Test Author</p>
            </footer>
        </article>
    </body>
    </html>
    """


@pytest.fixture
def sample_text_content():
    """Provide sample text content for testing."""
    return """
    # Artificial Intelligence in Healthcare
    
    Artificial Intelligence is revolutionizing healthcare delivery worldwide.
    From diagnostic imaging to drug discovery, AI technologies are enabling
    breakthroughs that were previously unimaginable.
    
    ## Key Applications
    
    1. **Medical Imaging**: AI can detect anomalies in X-rays, MRIs, and CT scans
    2. **Drug Discovery**: Machine learning accelerates the identification of new compounds
    3. **Personalized Medicine**: Treatment plans tailored to individual patients
    
    ## Benefits
    
    - Improved diagnostic accuracy
    - Faster treatment decisions
    - Reduced healthcare costs
    - Better patient outcomes
    
    ## Challenges
    
    Despite the promise, several challenges must be addressed:
    
    - Data privacy and security
    - Regulatory approval processes
    - Integration with existing systems
    - Training healthcare professionals
    
    ## Future Outlook
    
    The future of AI in healthcare is bright. As technology continues to evolve,
    we can expect even more innovative applications that will transform patient care.
    """


@pytest.fixture
def mock_crawl_result():
    """Provide a mock crawl result object matching Content dataclass."""
    from agent_crawler.crawler.base import Content
    return Content(
        url="https://example.com/article/test-page",
        title="Test Article Title",
        content="This is the extracted article content.",
        engine_used="jina",
        word_count=100,
        timestamp=datetime.now(),
        success=True,
        error_message=None
    )


@pytest.fixture
def mock_config():
    """Provide a mock configuration dictionary."""
    return {
        "default_engine": "jina",
        "jina_api_key": "test-jina-api-key-12345",
        "openai_api_key": "test-openai-api-key-12345",
        "claude_api_key": "test-claude-api-key-12345",
        "default_provider": "openai",
        "default_summary_level": "medium",
        "output_dir": "./test_output",
        "auto_fallback": True,
        "request_timeout": 30,
        "max_retries": 3,
        "retry_delay": 1.0,
        "cache_enabled": False
    }


@pytest.fixture
def mock_jina_api_response():
    """Provide a mock Jina Reader API response."""
    return {
        "data": {
            "title": "Test Article Title",
            "content": "This is the extracted article content from Jina Reader.",
            "url": "https://example.com/article/test-page"
        }
    }


@pytest.fixture
def mock_openai_api_response():
    """Provide a mock OpenAI API response."""
    return {
        "id": "chatcmpl-test123",
        "object": "chat.completion",
        "created": 1705317600,
        "model": "gpt-4",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "This is a generated summary of the article content."
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 50,
            "total_tokens": 150
        }
    }


@pytest.fixture
def mock_claude_api_response():
    """Provide a mock Claude API response."""
    return {
        "id": "msg_01Test123Claude",
        "type": "message",
        "role": "assistant",
        "model": "claude-3-opus-20240229",
        "content": [
            {
                "type": "text",
                "text": "This is a generated summary from Claude."
            }
        ],
        "stop_reason": "end_turn",
        "usage": {
            "input_tokens": 100,
            "output_tokens": 50
        }
    }


# ============================================================================
# Async Fixtures
# ============================================================================

@pytest.fixture
async def async_mock_crawler():
    """Provide an async mock crawler."""
    from agent_crawler.crawler.base import Content
    
    class MockCrawler:
        async def fetch(self, url):
            return Content(
                url=url,
                title="Mock Title",
                content="Mock content",
                engine_used="mock",
                word_count=10,
                timestamp=datetime.now(),
                success=True,
                error_message=None
            )
        
        async def health_check(self):
            return True
    
    return MockCrawler()


@pytest.fixture
async def async_mock_summarizer():
    """Provide an async mock summarizer."""
    class MockSummarizer:
        async def summarize(self, content, level="medium"):
            return f"Mock {level} summary of the content."
    
    return MockSummarizer()


# ============================================================================
# CLI Fixtures
# ============================================================================

@pytest.fixture
def cli_runner():
    """Provide a Click CLI test runner."""
    from click.testing import CliRunner
    return CliRunner()


# ============================================================================
# Utility Fixtures
# ============================================================================

@pytest.fixture
def temp_output_dir(tmp_path):
    """Provide a temporary output directory."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return str(output_dir)


@pytest.fixture
def sample_urls_list():
    """Provide a list of sample URLs."""
    return [
        "https://example.com/article/1",
        "https://example.com/article/2",
        "https://example.com/article/3",
        "https://blog.example.com/post/1",
        "https://news.example.com/story/1"
    ]
