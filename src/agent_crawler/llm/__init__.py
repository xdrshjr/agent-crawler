"""LLM module for AI-powered summarization.

This module provides:
    - Summarizer: Main interface for 4-level content summarization
    - BaseLLM: Abstract base class for LLM providers
    - OpenAILLM: OpenAI GPT implementation using httpx
    - ClaudeLLM: Anthropic Claude implementation using httpx
    - Prompts: Templates for all summary levels
    - Utilities: Token estimation and text chunking
"""

from agent_crawler.llm.summarizer import Summarizer
from agent_crawler.llm.base import BaseLLM, chunk_text, estimate_tokens, LLMError
from agent_crawler.llm.openai import OpenAILLM
from agent_crawler.llm.claude import ClaudeLLM
from agent_crawler.llm.prompts import PROMPTS, get_prompt, format_prompt

__all__ = [
    "Summarizer",
    "BaseLLM",
    "OpenAILLM",
    "ClaudeLLM",
    "chunk_text",
    "estimate_tokens",
    "LLMError",
    "PROMPTS",
    "get_prompt",
    "format_prompt",
]
