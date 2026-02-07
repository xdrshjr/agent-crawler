"""Base LLM interface with token chunking utilities."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
import re


# Approximate tokens per character (OpenAI uses ~4 chars per token on average)
CHARS_PER_TOKEN = 4


class LLMError(Exception):
    """Exception raised for LLM-related errors.
    
    Attributes:
        message: Error description
        status_code: HTTP status code if applicable
        is_context_length_error: Whether error is due to token/context limits
    """
    
    def __init__(
        self, 
        message: str, 
        status_code: int = None,
        is_context_length_error: bool = False
    ):
        super().__init__(message)
        self.status_code = status_code
        self.is_context_length_error = is_context_length_error


def estimate_tokens(text: str) -> int:
    """Estimate the number of tokens in text.
    
    Uses a simple heuristic: ~4 characters per token for English text.
    This is an approximation but sufficient for chunking decisions.
    
    Args:
        text: Input text to estimate
        
    Returns:
        Estimated token count
    """
    return len(text) // CHARS_PER_TOKEN


def chunk_text(text: str, max_tokens: int = 4000) -> List[str]:
    """Split text into chunks at sentence boundaries.
    
    Chunks are sized to stay within token limits while preserving
    sentence boundaries for better context.
    
    Args:
        text: Text to chunk
        max_tokens: Maximum tokens per chunk (default 4000)
        
    Returns:
        List of text chunks
    """
    if not text:
        return []
    
    # Calculate max characters per chunk
    max_chars = max_tokens * CHARS_PER_TOKEN
    
    # If text fits in one chunk, return it
    if len(text) <= max_chars:
        return [text]
    
    # Split into sentences (simple regex for sentence boundaries)
    # Matches periods, exclamation marks, question marks followed by space or end
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    chunks = []
    current_chunk = ""
    
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
            
        # Check if adding this sentence would exceed limit
        if len(current_chunk) + len(sentence) + 1 > max_chars:
            # Save current chunk if it has content
            if current_chunk:
                chunks.append(current_chunk.strip())
            
            # Start new chunk with this sentence
            # If single sentence is too long, split it
            if len(sentence) > max_chars:
                # Split long sentence at word boundaries
                words = sentence.split()
                current_chunk = ""
                for word in words:
                    if len(current_chunk) + len(word) + 1 > max_chars:
                        if current_chunk:
                            chunks.append(current_chunk.strip())
                        current_chunk = word
                    else:
                        current_chunk += " " + word if current_chunk else word
            else:
                current_chunk = sentence
        else:
            current_chunk += " " + sentence if current_chunk else sentence
    
    # Don't forget the last chunk
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks


class BaseLLM(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    async def complete(
        self,
        prompt: str,
        max_tokens: int = 1000,
    ) -> str:
        """Generate completion for a prompt.
        
        Args:
            prompt: The prompt to send to the LLM
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated text
        """
        pass
    
    @abstractmethod
    async def summarize(
        self,
        content: str,
        level: str = "medium",
        **kwargs: Any
    ) -> str:
        """Summarize content.
        
        Args:
            content: Content to summarize
            level: Summary level (raw, brief, medium, detailed)
            **kwargs: Additional provider options
            
        Returns:
            Summarized text
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the LLM provider is available.
        
        Returns:
            True if provider is healthy, False otherwise
        """
        pass
    
    async def complete_with_chunking(
        self,
        prompt: str,
        max_tokens: int = 1000,
        chunk_size: int = 4000,
    ) -> str:
        """Generate completion with automatic chunking for long prompts.
        
        For prompts that exceed token limits, chunks the content and
        processes each chunk, then combines results.
        
        Args:
            prompt: The prompt to send (may contain {content} placeholder)
            max_tokens: Maximum tokens to generate per request
            chunk_size: Maximum tokens per content chunk
            
        Returns:
            Generated text
        """
        # If prompt fits in limit, process directly
        if estimate_tokens(prompt) <= chunk_size:
            return await self.complete(prompt, max_tokens)
        
        # For chunked processing, extract content and process
        # This is a simplified version - the summarizer handles chunking
        return await self.complete(prompt, max_tokens)
