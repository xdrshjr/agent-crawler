"""Summary generator with 4-level summarization and token chunking."""

from typing import Optional, List
from agent_crawler.llm.base import BaseLLM, chunk_text, estimate_tokens, LLMError
from agent_crawler.llm.openai import OpenAILLM
from agent_crawler.llm.claude import ClaudeLLM
from agent_crawler.llm.prompts import format_prompt, get_prompt
from agent_crawler.config import ConfigData


class Summarizer:
    """Summarizer supporting multiple providers and summary levels.
    
    Summary Levels:
    - raw: No summarization, format content as clean Markdown
    - brief: 3-5 sentence summary with bullet points
    - medium: Sectioned summary with H2 headers
    - detailed: Comprehensive analysis with multiple sections
    
    Features:
    - Automatic token chunking for long content
    - Support for OpenAI and Claude providers
    - Consistent prompt templates across providers
    """
    
    # Default max tokens per chunk (leaving room for prompt overhead)
    DEFAULT_CHUNK_TOKENS = 3500
    
    # Max output tokens per summary level
    MAX_OUTPUT_TOKENS = {
        "raw": 2000,
        "brief": 200,
        "medium": 800,
        "detailed": 2000,
    }
    
    def __init__(
        self,
        provider: str = "openai",
        api_key: Optional[str] = None,
        chunk_tokens: int = 3500,
    ) -> None:
        """Initialize summarizer.
        
        Args:
            provider: LLM provider (openai, claude)
            api_key: API key (defaults to settings)
            chunk_tokens: Max tokens per content chunk
        """
        self.provider = provider
        self.api_key = api_key
        self.chunk_tokens = chunk_tokens
        self._llm: Optional[BaseLLM] = None
    
    def _get_llm(self) -> BaseLLM:
        """Lazy load LLM client."""
        if self._llm is None:
            if self.provider == "openai":
                api_key = self.api_key
                if not api_key:
                    raise LLMError(
                        "OpenAI API key required. "
                        "Set OPENAI_API_KEY environment variable."
                    )
                self._llm = OpenAILLM(api_key=api_key)
            elif self.provider == "claude":
                api_key = self.api_key
                if not api_key:
                    raise LLMError(
                        "Anthropic API key required. "
                        "Set ANTHROPIC_API_KEY environment variable."
                    )
                self._llm = ClaudeLLM(api_key=api_key)
            else:
                raise LLMError(f"Unknown provider: {self.provider}")
        return self._llm
    
    def _chunk_content(self, content: str) -> List[str]:
        """Split content into chunks for processing.
        
        Args:
            content: Content to chunk
            
        Returns:
            List of content chunks
        """
        return chunk_text(content, max_tokens=self.chunk_tokens)
    
    async def summarize(
        self,
        content: str,
        level: str = "medium",
    ) -> str:
        """Generate summary at specified level.
        
        Handles token limits via automatic chunking for long content.
        
        Args:
            content: Content to summarize
            level: Summary level (raw, brief, medium, detailed)
            
        Returns:
            Summarized text
            
        Raises:
            ValueError: If level is not recognized
        """
        # Validate level
        valid_levels = ["raw", "brief", "medium", "detailed"]
        if level not in valid_levels:
            raise ValueError(
                f"Unknown summary level: {level}. "
                f"Must be one of: {', '.join(valid_levels)}"
            )
        
        llm = self._get_llm()
        
        # Handle raw level - format content as Markdown
        if level == "raw":
            prompt = format_prompt(level, content)
            return await llm.complete(
                prompt,
                max_tokens=self.MAX_OUTPUT_TOKENS[level]
            )
        
        # Check if content needs chunking
        chunks = self._chunk_content(content)
        
        if len(chunks) == 1:
            # Single chunk - summarize directly
            prompt = format_prompt(level, chunks[0])
            return await llm.complete(
                prompt,
                max_tokens=self.MAX_OUTPUT_TOKENS[level]
            )
        else:
            # Multiple chunks - process each and combine
            return await self._summarize_chunks(chunks, level, llm)
    
    async def _summarize_chunks(
        self,
        chunks: List[str],
        level: str,
        llm: BaseLLM,
    ) -> str:
        """Summarize multiple chunks and combine results.
        
        Args:
            chunks: List of content chunks
            level: Target summary level
            llm: LLM client to use
            
        Returns:
            Combined summary
        """
        # Step 1: Summarize each chunk at brief level
        chunk_summaries = []
        for i, chunk in enumerate(chunks, 1):
            chunk_prompt = format_prompt(
                "brief",
                f"[Part {i} of {len(chunks)}]\n\n{chunk}"
            )
            summary = await llm.complete(
                chunk_prompt,
                max_tokens=self.MAX_OUTPUT_TOKENS["brief"]
            )
            chunk_summaries.append(summary)
        
        # Step 2: Combine summaries and generate final summary
        combined = "\n\n".join(
            f"Part {i}: {summary}"
            for i, summary in enumerate(chunk_summaries, 1)
        )
        
        # If combined is still too long, recursively summarize
        if estimate_tokens(combined) > self.chunk_tokens:
            sub_chunks = chunk_text(combined, max_tokens=self.chunk_tokens)
            combined = await self._summarize_chunks(sub_chunks, "medium", llm)
        
        final_prompt = format_prompt(level, combined)
        return await llm.complete(
            final_prompt,
            max_tokens=self.MAX_OUTPUT_TOKENS[level]
        )
    
    async def summarize_chunks_parallel(
        self,
        chunks: List[str],
        level: str = "brief",
    ) -> List[str]:
        """Summarize multiple chunks in parallel (if supported).
        
        Args:
            chunks: List of content chunks
            level: Summary level for each chunk
            
        Returns:
            List of chunk summaries
        """
        import asyncio
        
        llm = self._get_llm()
        
        async def summarize_chunk(i: int, chunk: str) -> str:
            prompt = format_prompt(
                level,
                f"[Part {i} of {len(chunks)}]\n\n{chunk}"
            )
            return await llm.complete(
                prompt,
                max_tokens=self.MAX_OUTPUT_TOKENS[level]
            )
        
        tasks = [
            summarize_chunk(i, chunk)
            for i, chunk in enumerate(chunks, 1)
        ]
        
        return await asyncio.gather(*tasks)
    
    def get_token_estimate(self, content: str) -> int:
        """Estimate token count for content.
        
        Args:
            content: Content to estimate
            
        Returns:
            Estimated token count
        """
        return estimate_tokens(content)
    
    def will_chunk(self, content: str) -> bool:
        """Check if content will require chunking.
        
        Args:
            content: Content to check
            
        Returns:
            True if content will be chunked
        """
        return estimate_tokens(content) > self.chunk_tokens
    
    async def health_check(self) -> bool:
        """Check if the LLM provider is available.
        
        Returns:
            True if provider is healthy
        """
        try:
            llm = self._get_llm()
            return await llm.health_check()
        except Exception:
            return False
    
    async def close(self) -> None:
        """Close the LLM client connection."""
        if self._llm:
            if hasattr(self._llm, 'close'):
                await self._llm.close()
