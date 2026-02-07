"""Prompt templates for LLM summarization.

This module defines prompt templates for all 4 summary levels:
- raw: Format content as clean Markdown
- brief: Quick 3-5 sentence summary
- medium: Sectioned summary with H2 headers
- detailed: Comprehensive analysis with structured sections
"""

from typing import Dict


# Prompt templates for each summary level
PROMPTS: Dict[str, str] = {
    "raw": """Format the following content as clean Markdown. 
Preserve the original content structure but clean up any HTML artifacts, 
improve readability with proper headings and formatting, and ensure the 
output is well-structured Markdown.

Content to format:
{content}

Please return only the formatted Markdown content without any additional commentary.""",

    "brief": """Summarize the following content in 3-5 sentences using bullet points.
Focus on the main points and key takeaways. Be concise but informative.

Content to summarize:
{content}

Please provide:
- 3-5 bullet points covering the main points
- Each bullet should be 1-2 sentences
- Focus on key information only""",

    "medium": """Provide a sectioned summary of the following content using H2 headers (##).
Organize the information into logical sections for easy reading.

Content to summarize:
{content}

Please structure your response with:
## Overview
A brief 2-3 sentence overview of the main topic.

## Key Points
3-5 important points or findings from the content.

## Main Content
A structured summary organized by themes or topics found in the content.

## Conclusion
A brief wrap-up of the significance or implications.""",

    "detailed": """Provide a comprehensive analysis of the following content with the following structure:

Content to analyze:
{content}

Please provide a detailed response with these sections:

## Overview
A thorough introduction to the topic, context, and scope (3-5 paragraphs).

## Key Points
The most important facts, data, and findings presented in the content, with explanations.

## Arguments & Analysis
The main arguments made, evidence presented, and any analysis or reasoning provided.

## Background & Context
Relevant historical context, related topics, or prerequisite knowledge needed to understand the content.

## Conclusions & Implications
Summary of conclusions reached, implications discussed, and any recommendations or future outlook mentioned.

## Notable Details
Important specifics, statistics, quotes, or examples that add depth to the summary.

Be thorough and comprehensive while maintaining clarity and organization.""",
}


def get_prompt(level: str) -> str:
    """Get the prompt template for a given summary level.
    
    Args:
        level: Summary level (raw, brief, medium, detailed)
        
    Returns:
        Prompt template string
        
    Raises:
        ValueError: If level is not recognized
    """
    if level not in PROMPTS:
        raise ValueError(
            f"Unknown summary level: {level}. "
            f"Must be one of: {', '.join(PROMPTS.keys())}"
        )
    return PROMPTS[level]


def format_prompt(level: str, content: str) -> str:
    """Format a prompt with the given content.
    
    Args:
        level: Summary level (raw, brief, medium, detailed)
        content: Content to include in the prompt
        
    Returns:
        Formatted prompt string ready to send to LLM
    """
    prompt_template = get_prompt(level)
    return prompt_template.format(content=content)
