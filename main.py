#!/usr/bin/env python3
"""Content Calendar Generator — CLI entry point.

Generate 90-day (or custom duration) content calendars for brands
using the Claude API. Supports multiple platforms, languages,
and output formats.

Usage:
    # Interactive mode
    python main.py

    # From config file
    python main.py --config config/sample_config.json

    # Quick generate with minimal args
    python main.py --brand "TechVibe" --industry "EdTech" --language english --format excel

    # Save config for reuse
    python main.py --save-config config/my_brand.json
"""

from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

from src.generators.calendar_generator import CalendarGenerator
from src.generators.config_loader import (
    interactive_config,
    load_config_from_file,
    save_config,
)
from src.exporters.excel_exporter import export_to_excel
from src.exporters.pdf_exporter import export_to_pdf
from src.models.schemas import (
    BrandProfile,
    CalendarConfig,
    Language,
    OutputContent,
    OutputFormat,
    Platform,
    PlatformConfig,
    PLATFORM_CONTENT_TYPES,
)

load_dotenv()
console = Console()
app = typer.Typer(
    name="content-calendar",
    help="Generate 90-day content calendars using Claude AI.",
    add_completion=False,
)


@app.command()
def generate(
    config: str = typer.Option(
        None, "--config", "-c", help="Path to JSON config file"
    ),
    brand: str = typer.Option(None, "--brand", "-b", help="Brand name"),
    industry: str = typer.Option(None, "--industry", "-i", help="Industry"),
    language: str = typer.Option(
        None, "--language", "-l", help="Language: english, hindi, hinglish"
    ),
    format: str = typer.Option(
        None, "--format", "-f", help="Output format: excel, pdf"
    ),
    content: str = typer.Option(
        None,
        "--content",
        help="Output content: scripts_only, scripts_editor_notes, "
        "scripts_editing_instructions, full",
    ),
    duration: int = typer.Option(90, "--duration", "-d", help="Duration in days"),
    output_dir: str = typer.Option("output", "--output-dir", "-o", help="Output directory"),
    save_config_path: str = typer.Option(
        None, "--save-config", help="Save config to this JSON path for reuse"
    ),
    api_key: str = typer.Option(
        None, "--api-key", help="Anthropic API key (or set ANTHROPIC_API_KEY env var)"
    ),
    model: str = typer.Option(
        "claude-sonnet-4-20250514",
        "--model",
        "-m",
        help="Claude model to use",
    ),
) -> None:
    """Generate a content calendar."""

    console.print(
        Panel(
            "[bold blue]Content Calendar Generator[/bold blue]\n"
            "Powered by Claude AI",
            expand=False,
        )
    )

    # Resolve API key
    resolved_key = api_key or os.getenv("ANTHROPIC_API_KEY")
    if not resolved_key:
        console.print(
            "[red]Error: No API key provided. Set ANTHROPIC_API_KEY environment "
            "variable or use --api-key flag.[/red]"
        )
        raise typer.Exit(code=1)

    # Build config
    if config:
        console.print(f"Loading config from [cyan]{config}[/cyan]...")
        cal_config = load_config_from_file(Path(config))
    elif brand and industry:
        # Quick mode with CLI args
        cal_config = _build_config_from_args(
            brand=brand,
            industry=industry,
            language=language,
            format_=format,
            content=content,
            duration=duration,
        )
    else:
        # Interactive mode
        cal_config = interactive_config()

    # Optionally save config
    if save_config_path:
        save_config(cal_config, Path(save_config_path))

    # Generate
    console.print(
        f"\n[bold]Generating {cal_config.duration_days}-day calendar for "
        f"[cyan]{cal_config.brand.brand_name}[/cyan]...[/bold]\n"
    )

    generator = CalendarGenerator(api_key=resolved_key, model=model)
    calendar = generator.generate(cal_config)

    # Export
    out_dir = Path(output_dir)
    timestamp = date.today().isoformat()
    safe_name = cal_config.brand.brand_name.replace(" ", "_").lower()

    if cal_config.output_format == OutputFormat.EXCEL:
        filename = f"{safe_name}_calendar_{timestamp}.xlsx"
        output_path = export_to_excel(
            calendar, out_dir / filename, cal_config.output_content
        )
    else:
        filename = f"{safe_name}_calendar_{timestamp}.pdf"
        output_path = export_to_pdf(
            calendar, out_dir / filename, cal_config.output_content
        )

    console.print(
        Panel(
            f"[bold green]Calendar generated successfully![/bold green]\n\n"
            f"Output: [cyan]{output_path}[/cyan]\n"
            f"Format: {cal_config.output_format.value.upper()}\n"
            f"Content: {cal_config.output_content.value}\n"
            f"Entries: {sum(len(w.entries) for w in calendar.weeks)} total",
            title="Done",
            expand=False,
        )
    )


def _build_config_from_args(
    brand: str,
    industry: str,
    language: str | None,
    format_: str | None,
    content: str | None,
    duration: int,
) -> CalendarConfig:
    """Build a CalendarConfig from quick CLI arguments."""
    lang = Language(language) if language else Language.ENGLISH
    out_fmt = OutputFormat(format_) if format_ else OutputFormat.EXCEL
    out_content = OutputContent(content) if content else OutputContent.FULL

    # Default: all 4 platforms at 3 posts/week
    platforms = []
    for p in Platform:
        platforms.append(
            PlatformConfig(
                platform=p,
                posts_per_week=3,
                content_types=PLATFORM_CONTENT_TYPES[p],
            )
        )

    return CalendarConfig(
        brand=BrandProfile(brand_name=brand, industry=industry),
        platforms=platforms,
        language=lang,
        start_date=date.today(),
        duration_days=duration,
        repurpose_content=True,
        output_format=out_fmt,
        output_content=out_content,
    )


if __name__ == "__main__":
    app()
