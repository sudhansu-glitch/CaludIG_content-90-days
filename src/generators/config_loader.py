"""Load calendar configuration from JSON file or interactive prompts."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from rich.console import Console
from rich.prompt import Confirm, IntPrompt, Prompt

from src.models.schemas import (
    BrandProfile,
    CalendarConfig,
    ContentType,
    Language,
    OutputContent,
    OutputFormat,
    Platform,
    PlatformConfig,
    PLATFORM_CONTENT_TYPES,
)

console = Console()


def load_config_from_file(path: Path) -> CalendarConfig:
    """Load configuration from a JSON file."""
    with open(path) as f:
        data = json.load(f)

    brand_data = data.get("brand", {})
    brand = BrandProfile(**brand_data)

    platforms = []
    for p_data in data.get("platforms", []):
        platform = Platform(p_data["platform"])
        content_types = [ContentType(ct) for ct in p_data.get("content_types", [])]
        if not content_types:
            content_types = PLATFORM_CONTENT_TYPES.get(platform, [])
        platforms.append(
            PlatformConfig(
                platform=platform,
                posts_per_week=p_data.get("posts_per_week", 3),
                content_types=content_types,
            )
        )

    start_date = date.fromisoformat(data["start_date"]) if "start_date" in data else date.today()

    return CalendarConfig(
        brand=brand,
        platforms=platforms,
        language=Language(data.get("language", "english")),
        start_date=start_date,
        duration_days=data.get("duration_days", 90),
        repurpose_content=data.get("repurpose_content", True),
        festivals=data.get("festivals", []),
        special_campaigns=data.get("special_campaigns", []),
        output_format=OutputFormat(data.get("output_format", "excel")),
        output_content=OutputContent(data.get("output_content", "full")),
        kpi_targets=data.get("kpi_targets", ""),
    )


def interactive_config() -> CalendarConfig:
    """Build configuration through interactive CLI prompts."""
    console.print("\n[bold blue]━━━ Content Calendar Generator ━━━[/bold blue]\n")

    # Brand info
    console.print("[bold]Brand Information[/bold]")
    brand_name = Prompt.ask("Brand name")
    industry = Prompt.ask("Industry")
    urls_raw = Prompt.ask("URLs (comma-separated, or leave empty)", default="")
    urls = [u.strip() for u in urls_raw.split(",") if u.strip()]
    target_audience = Prompt.ask("Target audience", default="")
    brand_voice = Prompt.ask(
        "Brand voice/tone",
        default="Professional yet approachable",
    )
    pillars_raw = Prompt.ask(
        "Content pillars (comma-separated)",
        default="Educational, Behind-the-scenes, Product, Testimonials",
    )
    content_pillars = [p.strip() for p in pillars_raw.split(",") if p.strip()]
    hashtag_strategy = Prompt.ask("Hashtag strategy", default="")
    visual_style = Prompt.ask("Visual style notes", default="")
    cta_strategy = Prompt.ask("CTA strategy", default="")
    competitor_urls_raw = Prompt.ask("Competitor URLs (comma-separated)", default="")
    competitor_urls = [u.strip() for u in competitor_urls_raw.split(",") if u.strip()]

    brand = BrandProfile(
        brand_name=brand_name,
        industry=industry,
        urls=urls,
        target_audience=target_audience,
        brand_voice=brand_voice,
        content_pillars=content_pillars,
        hashtag_strategy=hashtag_strategy,
        visual_style_notes=visual_style,
        cta_strategy=cta_strategy,
        competitor_urls=competitor_urls,
    )

    # Platforms
    console.print("\n[bold]Platform Configuration[/bold]")
    platform_choices = {
        "1": Platform.INSTAGRAM,
        "2": Platform.LINKEDIN,
        "3": Platform.TWITTER,
        "4": Platform.YOUTUBE,
    }
    console.print("Available platforms:")
    for key, p in platform_choices.items():
        console.print(f"  {key}. {p.value.capitalize()}")

    selected_raw = Prompt.ask(
        "Select platforms (comma-separated numbers)",
        default="1,2,3,4",
    )
    selected_keys = [k.strip() for k in selected_raw.split(",")]

    platforms: list[PlatformConfig] = []
    for key in selected_keys:
        platform = platform_choices.get(key)
        if not platform:
            continue
        posts_per_week = IntPrompt.ask(
            f"  Posts per week for {platform.value.capitalize()}",
            default=3,
        )
        default_types = PLATFORM_CONTENT_TYPES.get(platform, [])
        platforms.append(
            PlatformConfig(
                platform=platform,
                posts_per_week=posts_per_week,
                content_types=default_types,
            )
        )

    # Calendar settings
    console.print("\n[bold]Calendar Settings[/bold]")

    lang_choices = {"1": Language.ENGLISH, "2": Language.HINDI, "3": Language.HINGLISH}
    console.print("Language options: 1. English  2. Hindi  3. Hinglish")
    lang_key = Prompt.ask("Select language", default="1")
    language = lang_choices.get(lang_key, Language.ENGLISH)

    start_str = Prompt.ask("Start date (YYYY-MM-DD)", default=date.today().isoformat())
    start_date = date.fromisoformat(start_str)

    duration = IntPrompt.ask("Duration in days", default=90)

    repurpose = Confirm.ask("Repurpose content across platforms?", default=True)

    festivals_raw = Prompt.ask(
        "Key festivals (comma-separated)",
        default="",
    )
    festivals = [f.strip() for f in festivals_raw.split(",") if f.strip()]

    campaigns_raw = Prompt.ask("Special campaigns (comma-separated)", default="")
    campaigns = [c.strip() for c in campaigns_raw.split(",") if c.strip()]

    kpi_targets = Prompt.ask("KPI targets (optional)", default="")

    # Output settings
    console.print("\n[bold]Output Settings[/bold]")

    fmt_choices = {"1": OutputFormat.EXCEL, "2": OutputFormat.PDF}
    console.print("Output format: 1. Excel  2. PDF")
    fmt_key = Prompt.ask("Select format", default="1")
    output_format = fmt_choices.get(fmt_key, OutputFormat.EXCEL)

    content_choices = {
        "1": OutputContent.SCRIPTS_ONLY,
        "2": OutputContent.SCRIPTS_EDITOR_NOTES,
        "3": OutputContent.SCRIPTS_EDITING_INSTRUCTIONS,
        "4": OutputContent.FULL,
    }
    console.print("Output content:")
    console.print("  1. Scripts only")
    console.print("  2. Scripts + Editor notes")
    console.print("  3. Scripts + Editing instructions")
    console.print("  4. Full (scripts + editor notes + editing instructions)")
    content_key = Prompt.ask("Select output content", default="4")
    output_content = content_choices.get(content_key, OutputContent.FULL)

    return CalendarConfig(
        brand=brand,
        platforms=platforms,
        language=language,
        start_date=start_date,
        duration_days=duration,
        repurpose_content=repurpose,
        festivals=festivals,
        special_campaigns=campaigns,
        output_format=output_format,
        output_content=output_content,
        kpi_targets=kpi_targets,
    )


def save_config(config: CalendarConfig, path: Path) -> None:
    """Save configuration to a JSON file for reuse."""
    data = {
        "brand": {
            "brand_name": config.brand.brand_name,
            "industry": config.brand.industry,
            "urls": config.brand.urls,
            "target_audience": config.brand.target_audience,
            "brand_voice": config.brand.brand_voice,
            "content_pillars": config.brand.content_pillars,
            "hashtag_strategy": config.brand.hashtag_strategy,
            "visual_style_notes": config.brand.visual_style_notes,
            "cta_strategy": config.brand.cta_strategy,
            "competitor_urls": config.brand.competitor_urls,
        },
        "platforms": [
            {
                "platform": p.platform.value,
                "posts_per_week": p.posts_per_week,
                "content_types": [ct.value for ct in p.content_types],
            }
            for p in config.platforms
        ],
        "language": config.language.value,
        "start_date": config.start_date.isoformat(),
        "duration_days": config.duration_days,
        "repurpose_content": config.repurpose_content,
        "festivals": config.festivals,
        "special_campaigns": config.special_campaigns,
        "output_format": config.output_format.value,
        "output_content": config.output_content.value,
        "kpi_targets": config.kpi_targets,
    }

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    console.print(f"[green]Config saved to {path}[/green]")
