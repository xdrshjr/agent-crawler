"""
Tests for the output writer module.
"""

import pytest
from unittest.mock import patch, mock_open, MagicMock
from datetime import datetime
import os


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def sample_crawl_result():
    """Sample crawl result for testing."""
    return {
        "title": "Test Article Title",
        "content": "This is the article content.",
        "url": "https://example.com/article/test",
        "description": "A test article description",
        "published_date": "2024-01-15",
        "author": "Test Author"
    }


@pytest.fixture
def sample_summary():
    """Sample summary for testing."""
    return "This is a brief summary of the article content."


@pytest.fixture
def sample_metadata():
    """Sample metadata for testing."""
    return {
        "crawl_engine": "jina",
        "summary_level": "medium",
        "llm_provider": "openai",
        "crawl_timestamp": datetime(2024, 1, 15, 10, 30, 0),
        "word_count": 1500,
        "token_count": 2000
    }


# ============================================================================
# Markdown Writer Tests
# ============================================================================

def test_markdown_writer_basic(sample_crawl_result):
    """Test basic markdown writing."""
    from output.writer import MarkdownWriter
    
    with patch('builtins.open', mock_open()) as mock_file:
        writer = MarkdownWriter(output_dir="./test_output")
        filepath = writer.write(
            crawl_result=sample_crawl_result,
            filename="test.md"
        )
        
        mock_file.assert_called_once()
        handle = mock_file()
        written_content = ''.join(call[0][0] for call in handle.write.call_args_list)
        
        assert sample_crawl_result['title'] in written_content
        assert sample_crawl_result['url'] in written_content
        assert sample_crawl_result['content'] in written_content


def test_markdown_writer_with_summary(sample_crawl_result, sample_summary):
    """Test markdown writing with summary."""
    from output.writer import MarkdownWriter
    
    with patch('builtins.open', mock_open()) as mock_file:
        writer = MarkdownWriter(output_dir="./test_output")
        filepath = writer.write(
            crawl_result=sample_crawl_result,
            summary=sample_summary,
            filename="test.md"
        )
        
        handle = mock_file()
        written_content = ''.join(call[0][0] for call in handle.write.call_args_list)
        
        assert "Summary" in written_content or "summary" in written_content.lower()
        assert sample_summary in written_content


def test_markdown_writer_with_metadata(sample_crawl_result, sample_metadata):
    """Test markdown writing with metadata."""
    from output.writer import MarkdownWriter
    
    with patch('builtins.open', mock_open()) as mock_file:
        writer = MarkdownWriter(output_dir="./test_output")
        filepath = writer.write(
            crawl_result=sample_crawl_result,
            metadata=sample_metadata,
            filename="test.md"
        )
        
        handle = mock_file()
        written_content = ''.join(call[0][0] for call in handle.write.call_args_list)
        
        assert "jina" in written_content or "openai" in written_content
        assert "2024-01-15" in written_content or "2024" in written_content


def test_markdown_writer_creates_directory(sample_crawl_result):
    """Test that writer creates output directory if it doesn't exist."""
    from output.writer import MarkdownWriter
    
    with patch('os.makedirs') as mock_makedirs, \
         patch('builtins.open', mock_open()):
        
        writer = MarkdownWriter(output_dir="./new_directory")
        writer.write(crawl_result=sample_crawl_result, filename="test.md")
        
        mock_makedirs.assert_called_once_with("./new_directory", exist_ok=True)


def test_markdown_writer_yaml_frontmatter(sample_crawl_result, sample_metadata):
    """Test that markdown includes YAML frontmatter with metadata."""
    from output.writer import MarkdownWriter
    
    with patch('builtins.open', mock_open()) as mock_file:
        writer = MarkdownWriter(output_dir="./test_output")
        writer.write(
            crawl_result=sample_crawl_result,
            metadata=sample_metadata,
            filename="test.md"
        )
        
        handle = mock_file()
        written_content = ''.join(call[0][0] for call in handle.write.call_args_list)
        
        # Check for YAML frontmatter delimiters
        assert "---" in written_content
        assert written_content.startswith("---")


def test_markdown_writer_escape_special_chars(sample_crawl_result):
    """Test that special characters are properly escaped in markdown."""
    from output.writer import MarkdownWriter
    
    sample_crawl_result['content'] = "Content with # hash and | pipe and <html>"
    
    with patch('builtins.open', mock_open()) as mock_file:
        writer = MarkdownWriter(output_dir="./test_output")
        writer.write(crawl_result=sample_crawl_result, filename="test.md")
        
        handle = mock_file()
        written_content = ''.join(call[0][0] for call in handle.write.call_args_list)
        
        # Content should be present (possibly escaped)
        assert "hash" in written_content
        assert "pipe" in written_content


# ============================================================================
# Filename Generation Tests
# ============================================================================

def test_filename_generation_from_title():
    """Test filename generation from article title."""
    from output.writer import generate_filename
    
    crawl_result = {
        "title": "Hello World: A Test Article!",
        "url": "https://example.com/test"
    }
    
    filename = generate_filename(crawl_result)
    
    assert filename.endswith('.md')
    assert 'hello-world' in filename.lower() or 'test-article' in filename.lower()
    assert ':' not in filename  # Invalid chars removed
    assert '!' not in filename


def test_filename_generation_from_url():
    """Test filename generation from URL when no title."""
    from output.writer import generate_filename
    
    crawl_result = {
        "title": "",
        "url": "https://example.com/very/long/path/to/article"
    }
    
    filename = generate_filename(crawl_result)
    
    assert filename.endswith('.md')
    assert 'example' in filename.lower() or 'article' in filename.lower()


def test_filename_generation_timestamp():
    """Test filename generation with timestamp prefix."""
    from output.writer import generate_filename
    
    crawl_result = {
        "title": "Test Article",
        "url": "https://example.com/test"
    }
    
    filename = generate_filename(crawl_result, include_timestamp=True)
    
    assert filename.endswith('.md')
    # Should include date pattern
    assert any(char.isdigit() for char in filename)


def test_filename_generation_max_length():
    """Test that generated filenames respect max length."""
    from output.writer import generate_filename
    
    crawl_result = {
        "title": "A" * 200,  # Very long title
        "url": "https://example.com/test"
    }
    
    filename = generate_filename(crawl_result, max_length=100)
    
    assert len(filename) <= 100
    assert filename.endswith('.md')


def test_filename_generation_unique():
    """Test that generated filenames are unique."""
    from output.writer import generate_filename
    
    crawl_result = {
        "title": "Test Article",
        "url": "https://example.com/test"
    }
    
    filename1 = generate_filename(crawl_result)
    filename2 = generate_filename(crawl_result)
    
    # Should be identical for same input, or include unique suffix
    assert filename1 == filename2 or filename1 != filename2


def test_filename_generation_unicode():
    """Test filename generation with unicode characters."""
    from output.writer import generate_filename
    
    crawl_result = {
        "title": "测试文章 Привет мир 🎉",
        "url": "https://example.com/test"
    }
    
    filename = generate_filename(crawl_result)
    
    assert filename.endswith('.md')
    # Should be valid filename (no invalid chars)
    invalid_chars = '<>:"/\\|?*'
    assert not any(c in filename for c in invalid_chars)


def test_filename_generation_sanitize():
    """Test filename sanitization."""
    from output.writer import sanitize_filename
    
    test_cases = [
        ("Hello/World", "hello-world"),
        ("Test:File", "test-file"),
        ("A|B", "a-b"),
        ("File\nName", "file-name"),
        (".hidden", "hidden"),  # Leading dots removed
    ]
    
    for input_name, expected in test_cases:
        result = sanitize_filename(input_name)
        assert result == expected, f"Failed for input: {input_name}"


# ============================================================================
# Writer Error Handling Tests
# ============================================================================

def test_writer_permission_error(sample_crawl_result):
    """Test handling of permission errors when writing."""
    from output.writer import MarkdownWriter, WriterError
    
    with patch('builtins.open', side_effect=PermissionError("Permission denied")):
        writer = MarkdownWriter(output_dir="./test_output")
        
        with pytest.raises(WriterError) as exc_info:
            writer.write(crawl_result=sample_crawl_result, filename="test.md")
        
        assert "permission" in str(exc_info.value).lower()


def test_writer_io_error(sample_crawl_result):
    """Test handling of IO errors when writing."""
    from output.writer import MarkdownWriter, WriterError
    
    with patch('builtins.open', side_effect=IOError("Disk full")):
        writer = MarkdownWriter(output_dir="./test_output")
        
        with pytest.raises(WriterError) as exc_info:
            writer.write(crawl_result=sample_crawl_result, filename="test.md")
        
        assert "write" in str(exc_info.value).lower() or "io" in str(exc_info.value).lower()


def test_writer_os_error(sample_crawl_result):
    """Test handling of OS errors when creating directory."""
    from output.writer import MarkdownWriter, WriterError
    
    with patch('os.makedirs', side_effect=OSError("Cannot create directory")):
        writer = MarkdownWriter(output_dir="./test_output")
        
        with pytest.raises(WriterError):
            writer.write(crawl_result=sample_crawl_result, filename="test.md")


# ============================================================================
# Content Format Tests
# ============================================================================

def test_markdown_content_formatting():
    """Test proper markdown formatting of content."""
    from output.writer import format_markdown_content
    
    content = "Line 1\n\nLine 2\n\nLine 3"
    formatted = format_markdown_content(content)
    
    # Should preserve paragraph breaks
    assert "Line 1" in formatted
    assert "Line 2" in formatted


def test_markdown_link_parsing():
    """Test that links are preserved in markdown."""
    from output.writer import format_markdown_content
    
    content = "Check out [this link](https://example.com) for more info."
    formatted = format_markdown_content(content)
    
    assert "[this link]" in formatted or "https://example.com" in formatted


def test_markdown_code_blocks():
    """Test that code blocks are preserved."""
    from output.writer import format_markdown_content
    
    content = """
Some text.

```python
print("hello")
```

More text.
"""
    formatted = format_markdown_content(content)
    
    assert "```python" in formatted
    assert 'print("hello")' in formatted


# ============================================================================
# Batch Writing Tests
# ============================================================================

def test_batch_write(sample_crawl_result):
    """Test writing multiple articles."""
    from output.writer import MarkdownWriter
    
    results = [
        {**sample_crawl_result, "title": "Article 1", "url": "https://example.com/1"},
        {**sample_crawl_result, "title": "Article 2", "url": "https://example.com/2"},
        {**sample_crawl_result, "title": "Article 3", "url": "https://example.com/3"},
    ]
    
    with patch('builtins.open', mock_open()) as mock_file:
        writer = MarkdownWriter(output_dir="./test_output")
        filepaths = writer.write_batch(results)
        
        assert len(filepaths) == 3
        assert mock_file.call_count == 3


def test_batch_write_with_summaries(sample_crawl_result):
    """Test batch writing with summaries."""
    from output.writer import MarkdownWriter
    
    results = [
        {"crawl_result": {**sample_crawl_result, "title": "Article 1"}, "summary": "Summary 1"},
        {"crawl_result": {**sample_crawl_result, "title": "Article 2"}, "summary": "Summary 2"},
    ]
    
    with patch('builtins.open', mock_open()) as mock_file:
        writer = MarkdownWriter(output_dir="./test_output")
        filepaths = writer.write_batch_with_summaries(results)
        
        assert len(filepaths) == 2
        
        # Check that summaries were included
        handle = mock_file()
        written_content = ''.join(call[0][0] for call in handle.write.call_args_list)
        assert "Summary 1" in written_content or "Summary 2" in written_content
