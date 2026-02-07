"""OpenAI LLM implementation using httpx."""

import httpx
from typing import Any, Optional
from agent_crawler.llm.base import BaseLLM, chunk_text
from agent_crawler.llm.prompts import format_prompt


class OpenAILLM(BaseLLM):
    """OpenAI GPT API wrapper using httpx.
    
    Also supports OpenAI-compatible APIs like Moonshot, DeepSeek, etc.
    """
    
    DEFAULT_API_URL = "https://api.openai.com/v1/chat/completions"
    
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-3.5-turbo",
        timeout: float = 60.0,
        base_url: str = "",
    ) -> None:
        """Initialize OpenAI client.
        
        Args:
            api_key: OpenAI API key
            model: Model to use for summarization
            timeout: Request timeout in seconds
            base_url: Custom API base URL (for Moonshot, DeepSeek, etc.)
        """
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
        
        # Support custom base URL for OpenAI-compatible APIs
        if base_url:
            self.API_URL = f"{base_url.rstrip('/')}/chat/completions"
        else:
            self.API_URL = self.DEFAULT_API_URL
    
    def _get_client(self) -> httpx.AsyncClient:
        """Get or create httpx client."""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client
    
    async def complete(
        self,
        prompt: str,
        max_tokens: int = 1000,
    ) -> str:
        """Generate completion using OpenAI API.
        
        Args:
            prompt: The prompt to send
            max_tokens: Maximum tokens to generate
            
        Returns:
            Generated text
            
        Raises:
            ValueError: If API key is missing
            RuntimeError: If API call fails
        """
        if not self.api_key:
            raise ValueError("OpenAI API key is required")
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }
        
        client = self._get_client()
        
        try:
            response = await client.post(
                self.API_URL,
                headers=headers,
                json=payload,
            )
            
            # Handle rate limiting
            if response.status_code == 429:
                raise RuntimeError(
                    "OpenAI API rate limit exceeded. Please try again later."
                )
            
            # Handle authentication errors
            if response.status_code == 401:
                raise RuntimeError(
                    "OpenAI API authentication failed. Check your API key."
                )
            
            # Handle other errors
            if response.status_code != 200:
                error_text = response.text
                raise RuntimeError(
                    f"OpenAI API error ({response.status_code}): {error_text}"
                )
            
            data = response.json()
            
            # Extract generated text
            if "choices" in data and len(data["choices"]) > 0:
                return data["choices"][0]["message"]["content"].strip()
            else:
                raise RuntimeError("Unexpected OpenAI API response format")
                
        except httpx.TimeoutException:
            raise RuntimeError(f"OpenAI API request timed out after {self.timeout}s")
        except httpx.RequestError as e:
            raise RuntimeError(f"OpenAI API request failed: {e}")
    
    async def summarize(
        self,
        content: str,
        level: str = "medium",
        **kwargs: Any
    ) -> str:
        """Summarize using OpenAI GPT.
        
        Args:
            content: Content to summarize
            level: Summary level (raw, brief, medium, detailed)
            **kwargs: Additional options
            
        Returns:
            Summarized text
        """
        # Handle raw level - just format
        if level == "raw":
            prompt = format_prompt(level, content)
            return await self.complete(prompt, max_tokens=2000)
        
        # Handle long content via chunking
        max_content_tokens = 3500  # Leave room for prompt overhead
        chunks = chunk_text(content, max_tokens=max_content_tokens)
        
        if len(chunks) == 1:
            # Single chunk - process directly
            prompt = format_prompt(level, chunks[0])
            max_tokens = {
                "brief": 200,
                "medium": 800,
                "detailed": 2000,
            }.get(level, 800)
            return await self.complete(prompt, max_tokens=max_tokens)
        else:
            # Multiple chunks - summarize each and combine
            chunk_summaries = []
            for i, chunk in enumerate(chunks, 1):
                chunk_prompt = format_prompt(
                    "brief",
                    f"[Part {i}/{len(chunks)}]\n\n{chunk}"
                )
                summary = await self.complete(chunk_prompt, max_tokens=200)
                chunk_summaries.append(summary)
            
            # Combine chunk summaries for final summary
            combined = "\n\n".join(chunk_summaries)
            final_prompt = format_prompt(level, combined)
            max_tokens = {
                "brief": 200,
                "medium": 800,
                "detailed": 2000,
            }.get(level, 800)
            return await self.complete(final_prompt, max_tokens=max_tokens)
    
    async def health_check(self) -> bool:
        """Check OpenAI API availability.
        
        Returns:
            True if API is accessible
        """
        if not self.api_key:
            return False
        
        try:
            # Make a minimal API call to check availability
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": "Hi"}],
                "max_tokens": 1,
            }
            
            client = self._get_client()
            response = await client.post(
                self.API_URL,
                headers=headers,
                json=payload,
            )
            
            return response.status_code == 200
            
        except Exception:
            return False
    
    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
