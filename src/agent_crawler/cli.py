"""CLI entry point for agent_crawler using Typer and Rich."""

import asyncio
import sys
import os
from pathlib import Path
from typing import Optional
from datetime import datetime
from urllib.parse import urlparse

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.panel import Panel
from rich.text import Text
from rich.table import Table

from agent_crawler.config import (
    load_config, create_default_config, get_config_path,
    ConfigError, ConfigData
)
from agent_crawler.crawler import CrawlerEngine
from agent_crawler.crawler.base import CrawlerError
from agent_crawler.llm.summarizer import Summarizer
from agent_crawler.output.writer import OutputWriter, WriterError


# Version
__version__ = "1.0.0"

# Rich console for beautiful output
console = Console()

# Create Typer app with enhanced help
app = typer.Typer(
    name="agent-crawl",
    help="""
    [bold blue]Web Crawler with AI Summarization[/bold blue]

    Crawl URLs and generate AI-powered summaries at different detail levels.

    [bold]Quick Start:[/bold]
      agent-crawl https://example.com

    [bold]For more help:[/bold]
      agent-crawl --help
      agent-crawl crawl --help
    """,
    rich_markup_mode="rich",
    add_completion=False,
    no_args_is_help=True,
)


class LLMError(Exception):
    """Exception raised for LLM-related errors."""
    pass


def version_callback(value: bool) -> None:
    """Show version and exit."""
    if value:
        console.print(f"[bold blue]agent_crawler[/bold blue] version {__version__}")
        raise typer.Exit()


def _format_error(error_type: str, message: str, suggestion: str = "") -> None:
    """Format and print user-friendly error message.

    Args:
        error_type: Type of error (e.g., "Config Error", "Crawler Error")
        message: Error message
        suggestion: Optional suggestion for fixing the issue
    """
    console.print()
    console.print(Panel(
        f"[bold red]{error_type}[/bold red]\n\n{message}",
        title="[bold red]✗ Error[/bold red]",
        border_style="red"
    ))
    if suggestion:
        console.print(f"\n[dim]💡 {suggestion}[/dim]")
    console.print()


# Main crawl command (also the default)
@app.command(
    name="crawl",
    help="""
    Crawl a URL and generate an AI summary.

    [bold]Arguments:[/bold]
      URL        The webpage URL to crawl (required)

    [bold]Options:[/bold]
      --engine      Crawler engine: auto|jina|puppeteer [default: auto]
      --summary     Summary detail: raw|brief|medium|detailed [default: medium]
      --provider    LLM provider: openai|claude [default: from config]
      --output-dir  Custom output directory [default: ~/agent_crawler-output]
      --verbose     Show detailed progress information
      --version     Show version and exit

    [bold]Examples:[/bold]

    • Crawl with defaults (auto engine, medium summary):
      [cyan]agent-crawl https://example.com[/cyan]

    • Use Jina engine only (faster, may fail on JS-heavy sites):
      [cyan]agent-crawl https://example.com --engine jina[/cyan]

    • Generate brief 1-2 sentence summary:
      [cyan]agent-crawl https://example.com --summary brief[/cyan]

    • Create detailed multi-section summary with Claude:
      [cyan]agent-crawl https://example.com --summary detailed --provider claude[/cyan]

    • Save to custom directory:
      [cyan]agent-crawl https://example.com --output-dir ./my-crawls[/cyan]

    • Full example with all options:
      [cyan]agent-crawl https://example.com --engine puppeteer --summary detailed --provider openai --verbose[/cyan]
    """,
)
def crawl(
    url: str = typer.Argument(
        ...,
        help="URL to crawl (e.g., https://example.com)",
        metavar="URL",
        show_default=False,
    ),
    engine: Optional[str] = typer.Option(
        None,
        "--engine",
        "-e",
        help="Crawler engine: [auto|jina|puppeteer]",
        case_sensitive=False,
        show_default="from config (auto)",
    ),
    summary: str = typer.Option(
        "medium",
        "--summary",
        "-s",
        "--level",
        "-l",
        help="Summary detail level: [raw|brief|medium|detailed] (alias: --level)",
        case_sensitive=False,
        show_default=True,
    ),
    provider: Optional[str] = typer.Option(
        None,
        "--provider",
        "-p",
        help="LLM provider: [openai|claude] (override config)",
        case_sensitive=False,
        show_default="from config",
    ),
    output_dir: Optional[Path] = typer.Option(
        None,
        "--output-dir",
        "-o",
        help="Output directory (override config)",
        exists=False,
        file_okay=False,
        dir_okay=True,
        show_default="~/agent_crawler-output",
    ),
    config_path: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Custom config file path",
        exists=True,
        file_okay=True,
        dir_okay=False,
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Enable verbose output with full progress details",
        show_default=True,
    ),
    version: Optional[bool] = typer.Option(
        None,
        "--version",
        callback=version_callback,
        is_eager=True,
        help="Show version and exit",
    ),
) -> None:
    """Crawl a URL and generate an AI summary."""
    asyncio.run(_async_crawl(
        url=url,
        engine=engine,
        summary=summary,
        provider=provider,
        output_dir=output_dir,
        config_path=config_path,
        verbose=verbose,
    ))


async def _async_crawl(
    url: str,
    engine: Optional[str],
    summary: str,
    provider: Optional[str],
    output_dir: Optional[Path],
    config_path: Optional[Path],
    verbose: bool,
) -> None:
    """Async implementation of crawl command with comprehensive error handling."""

    # Validate summary level
    valid_levels = ["raw", "brief", "medium", "detailed"]
    if summary not in valid_levels:
        _format_error(
            "Invalid Summary Level",
            f"'{summary}' is not a valid summary level.",
            f"Use one of: {', '.join(valid_levels)}"
        )
        raise typer.Exit(code=1)

    # Load configuration with proper error handling (E3-002)
    try:
        config_dict = load_config(str(config_path) if config_path else None)
        config = ConfigData.from_dict(config_dict)
    except ConfigError as e:
        _format_error(
            "Configuration Error",
            str(e),
            "Run 'agent-crawl config init' to create a default configuration file."
        )
        raise typer.Exit(code=1)
    except Exception as e:
        _format_error(
            "Unexpected Error",
            f"Failed to load configuration: {e}",
            "Check that your config file exists and is valid YAML/JSON."
        )
        raise typer.Exit(code=1)

    # Determine settings (CLI overrides config)
    engine_to_use = engine or config.default_engine
    provider_to_use = provider or config.llm_provider
    output_dir_to_use = output_dir or Path(config.output_dir)

    if verbose:
        # Show configuration table
        table = Table(title="Configuration", show_header=False, border_style="dim")
        table.add_column("Setting", style="cyan")
        table.add_column("Value", style="white")
        table.add_row("URL", url)
        table.add_row("Engine", engine_to_use)
        table.add_row("Summary Level", summary)
        table.add_row("Provider", provider_to_use)
        table.add_row("Output Directory", str(output_dir_to_use))
        console.print(table)
        console.print()

    # Validate URL
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        _format_error(
            "Invalid URL",
            f"'{url}' is not a valid URL.",
            "Make sure to include the scheme (https://) or just use the domain name."
        )
        raise typer.Exit(code=1)

    # Ensure URL has scheme
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    # Crawl content with progress bar (E3-004)
    content = None
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(complete_style="cyan", finished_style="green"),
            TaskProgressColumn(),
            console=console,
            transient=not verbose,
        ) as progress:
            crawl_task = progress.add_task(
                f"[cyan]Crawling with {engine_to_use} engine...",
                total=None
            )

            try:
                crawler_engine = CrawlerEngine()

                # Use context manager for Puppeteer if needed
                if engine_to_use == "puppeteer":
                    async with crawler_engine as eng:
                        content = await eng.fetch(url, engine=engine_to_use)
                else:
                    content = await crawler_engine.fetch(url, engine=engine_to_use)

                progress.update(crawl_task, completed=100, total=100)

            except CrawlerError as e:
                progress.stop()
                _format_error(
                    "Crawler Error",
                    str(e),
                    "Try using --engine puppeteer for JavaScript-heavy sites, "
                    "or check that the URL is accessible."
                )
                raise typer.Exit(code=1)
            except Exception as e:
                progress.stop()
                _format_error(
                    "Crawling Failed",
                    f"An unexpected error occurred: {e}",
                    "Try again with --verbose for more details."
                )
                raise typer.Exit(code=1)

    except typer.Exit:
        raise
    except Exception as e:
        _format_error(
            "Crawling Failed",
            f"Could not crawl the URL: {e}",
            "Check your internet connection and try again."
        )
        raise typer.Exit(code=1)

    if not content or not content.success:
        error_msg = content.error_message if content else "Unknown error"
        _format_error(
            "Crawling Failed",
            error_msg or "Could not retrieve content from the URL.",
            "The site may be blocking crawlers. Try --engine puppeteer for better compatibility."
        )
        raise typer.Exit(code=1)

    console.print(f"[green]✓[/green] Crawled [bold]{content.title or 'Untitled'}[/bold]")
    if verbose:
        console.print(f"[dim]  Words: {content.word_count} | Engine: {content.engine_used}[/dim]")

    # Generate summary if not raw
    summary_text = ""
    if summary != "raw":
        llm_config = config.get_llm_config()

        # Check if API key is set with better error message
        if not llm_config.get("api_key"):
            # Get detailed error message from config
            error_msg = config.get_api_key_error(provider_to_use)
            
            console.print()
            console.print(Panel(
                f"[bold yellow]⚠ API Key Missing[/bold yellow]\n\n{error_msg}",
                border_style="yellow"
            ))
            console.print()
            summary_text = "_Summary skipped: No API key configured_"
        else:
            # Progress bar for summary generation (E3-004)
            try:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    BarColumn(complete_style="cyan", finished_style="green"),
                    console=console,
                    transient=not verbose,
                ) as progress:
                    summary_task = progress.add_task(
                        f"[cyan]Generating {summary} summary with {provider_to_use}...",
                        total=None
                    )

                    try:
                        summarizer = Summarizer(
                            provider=provider_to_use,
                            api_key=llm_config.get("api_key")
                        )
                        summary_text = await summarizer.summarize(content.content, level=summary)
                        progress.update(summary_task, completed=100, total=100)

                    except ValueError as e:
                        progress.stop()
                        raise LLMError(str(e))
                    except Exception as e:
                        progress.stop()
                        raise LLMError(f"Failed to generate summary: {e}")

                console.print(f"[green]✓[/green] Generated {summary} summary")

            except LLMError as e:
                _format_error(
                    "LLM Error",
                    str(e),
                    "Check your API key and try again. Use --summary raw to skip summarization."
                )
                summary_text = f"_Summary generation failed: {e}_"
            except Exception as e:
                _format_error(
                    "Summary Failed",
                    f"Could not generate summary: {e}",
                    "Use --summary raw to skip summarization."
                )
                summary_text = f"_Summary generation failed: {e}_"

    # Write output
    try:
        writer = OutputWriter(
            output_dir=str(output_dir_to_use),
            filename_template=config.filename_template
        )

        output_path = await writer.write(
            content=content,
            summary=summary_text,
            summary_level=summary,
            llm_provider=provider_to_use if summary != "raw" else "none"
        )

        console.print(f"[green]✓[/green] Saved to [cyan]{output_path}[/cyan]")

    except WriterError as e:
        _format_error(
            "Output Error",
            str(e),
            "Check that the output directory is writable."
        )
        raise typer.Exit(code=1)
    except Exception as e:
        _format_error(
            "Save Failed",
            f"Could not save output: {e}",
            "Try specifying a different --output-dir."
        )
        raise typer.Exit(code=1)

    # Show success panel
    if not verbose:
        success_text = Text()
        success_text.append(f"Title: ", style="bold")
        success_text.append(f"{content.title or 'Untitled'}\n")
        success_text.append(f"Words: ", style="bold")
        success_text.append(f"{content.word_count}\n")
        success_text.append(f"Engine: ", style="bold")
        success_text.append(f"{content.engine_used}\n")
        success_text.append(f"Summary: ", style="bold")
        success_text.append(f"{summary}\n")
        success_text.append(f"Output: ", style="bold")
        success_text.append(str(output_path))

        console.print()
        console.print(Panel(
            success_text,
            title="[bold green]✓ Successfully saved[/bold green]",
            border_style="green"
        ))


# Config subcommand group
config_app = typer.Typer(
    help="Configuration management commands",
    rich_markup_mode="rich",
)
app.add_typer(config_app, name="config")


@config_app.command("init")
def config_init(
    config_path: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Custom config file path",
    ),
) -> None:
    """Initialize configuration file with defaults."""
    path = str(config_path) if config_path else None

    try:
        actual_path = path or get_config_path()

        if os.path.exists(actual_path):
            console.print(f"[yellow]⚠ Config already exists at {actual_path}[/yellow]")
            console.print("[dim]Use 'agent-crawl config show' to view current settings.[/dim]")
            raise typer.Exit(code=0)

        config = create_default_config(path)
        console.print(f"[green]✓[/green] Created config at [cyan]{actual_path}[/cyan]")
        console.print("\n[dim]Edit this file to add your API keys:[/dim]")
        console.print("  • llm.openai.api_key for OpenAI")
        console.print("  • llm.claude.api_key for Claude")
        console.print("  • search.brave.api_key for Brave Search (optional)")
        console.print("\n[dim]Or use environment variables:[/dim]")
        console.print("  • export OPENAI_API_KEY=your-key")
        console.print("  • export CLAUDE_API_KEY=your-key")
        console.print("  • export BRAVE_API_KEY=your-key")
        console.print("\n[dim]Or use commands like:[/dim]")
        console.print("  [cyan]agent-crawl config set llm.openai.api_key YOUR_KEY[/cyan]")

    except Exception as e:
        _format_error(
            "Config Init Failed",
            str(e),
            "Check that you have write permissions for the config directory."
        )
        raise typer.Exit(code=1)


@config_app.command("show")
def config_show(
    config_path: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Config file path",
        exists=True,
    ),
) -> None:
    """Show current configuration."""
    try:
        config_dict = load_config(str(config_path) if config_path else None)
        config = ConfigData.from_dict(config_dict)

        table = Table(title="Current Configuration", border_style="cyan")
        table.add_column("Setting", style="cyan")
        table.add_column("Value", style="white")

        table.add_row("LLM Provider", config.llm_provider)
        table.add_row("OpenAI Model", config.openai_model)
        table.add_row("Claude Model", config.claude_model)
        table.add_row("Default Engine", config.default_engine)
        table.add_row("Output Directory", config.output_dir)
        table.add_row("Filename Template", config.filename_template)
        table.add_row("OpenAI API Key", "✓ Set" if config.openai_api_key else "✗ Not set")
        table.add_row("Claude API Key", "✓ Set" if config.claude_api_key else "✗ Not set")
        table.add_row("Brave API Key", "✓ Set" if config.brave_api_key else "✗ Not set")

        console.print(table)

    except Exception as e:
        _format_error(
            "Config Show Failed",
            str(e),
            "Run 'agent-crawl config init' first to create a configuration file."
        )
        raise typer.Exit(code=1)


@config_app.command("get")
def config_get(
    key: str = typer.Argument(..., help="Configuration key (supports dot notation, e.g., 'llm.provider')"),
    config_path: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Config file path",
    ),
) -> None:
    """Get a configuration value."""
    try:
        config = load_config(str(config_path) if config_path else None)

        # Navigate nested keys
        keys = key.split('.')
        value = config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                value = None
            if value is None:
                break

        if value is not None:
            console.print(value)
        else:
            console.print(f"[yellow]Key '{key}' not found[/yellow]")
            raise typer.Exit(code=1)

    except Exception as e:
        _format_error(
            "Config Get Failed",
            str(e),
            "Use dot notation for nested keys (e.g., 'llm.provider')."
        )
        raise typer.Exit(code=1)


@config_app.command("set")
def config_set(
    key: str = typer.Argument(..., help="Configuration key (supports dot notation)"),
    value: str = typer.Argument(..., help="Configuration value"),
    config_path: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Config file path",
    ),
) -> None:
    """Set a configuration value."""
    from agent_crawler.config import update_config

    try:
        # Try to parse value as boolean or number
        if value.lower() == "true":
            parsed_value = True
        elif value.lower() == "false":
            parsed_value = False
        elif value.isdigit():
            parsed_value = int(value)
        else:
            parsed_value = value

        update_config(key, parsed_value, str(config_path) if config_path else None)
        console.print(f"[green]✓[/green] Set {key} = {parsed_value}")

    except ConfigError as e:
        _format_error("Config Set Failed", str(e))
        raise typer.Exit(code=1)
    except Exception as e:
        _format_error(
            "Config Set Failed",
            str(e),
            "Make sure the config file exists (run 'agent-crawl config init')."
        )
        raise typer.Exit(code=1)


# Backward compatibility: Click-style interface for tests
def main() -> None:
    """Entry point for the CLI."""
    app()


# Create a Click-compatible CLI object for tests
# This allows tests to use click.testing.CliRunner
# NOTE: This section is disabled due to Click/Typer compatibility issues
# Tests should use the Typer app directly via subprocess or async calls
cli = app


if __name__ == "__main__":
    main()
