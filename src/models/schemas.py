"""Data models for the content calendar generator."""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Platform(str, Enum):
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    TWITTER = "twitter"
    YOUTUBE = "youtube"


class Language(str, Enum):
    ENGLISH = "english"
    HINDI = "hindi"
    HINGLISH = "hinglish"


class OutputFormat(str, Enum):
    PDF = "pdf"
    EXCEL = "excel"


class OutputContent(str, Enum):
    SCRIPTS_ONLY = "scripts_only"
    SCRIPTS_EDITOR_NOTES = "scripts_editor_notes"
    SCRIPTS_EDITING_INSTRUCTIONS = "scripts_editing_instructions"
    FULL = "full"  # scripts + editor notes + editing instructions


class ContentType(str, Enum):
    # Instagram
    REEL = "reel"
    CAROUSEL = "carousel"
    STORY = "story"
    STATIC_POST = "static_post"
    # LinkedIn
    TEXT_POST = "text_post"
    ARTICLE = "article"
    DOCUMENT_POST = "document_post"
    POLL = "poll"
    # Twitter
    TWEET = "tweet"
    THREAD = "thread"
    # YouTube
    LONG_VIDEO = "long_video"
    SHORT = "short"
    COMMUNITY_POST = "community_post"


# Which content types belong to which platform
PLATFORM_CONTENT_TYPES: dict[Platform, list[ContentType]] = {
    Platform.INSTAGRAM: [
        ContentType.REEL,
        ContentType.CAROUSEL,
        ContentType.STORY,
        ContentType.STATIC_POST,
    ],
    Platform.LINKEDIN: [
        ContentType.TEXT_POST,
        ContentType.ARTICLE,
        ContentType.DOCUMENT_POST,
        ContentType.POLL,
    ],
    Platform.TWITTER: [
        ContentType.TWEET,
        ContentType.THREAD,
    ],
    Platform.YOUTUBE: [
        ContentType.LONG_VIDEO,
        ContentType.SHORT,
        ContentType.COMMUNITY_POST,
    ],
}


class PlatformConfig(BaseModel):
    """Per-platform posting configuration."""

    platform: Platform
    posts_per_week: int = Field(default=3, ge=1, le=21)
    content_types: list[ContentType] = Field(default_factory=list)


class BrandProfile(BaseModel):
    """Complete brand information for calendar generation."""

    brand_name: str
    industry: str
    urls: list[str] = Field(default_factory=list)
    target_audience: str = ""
    brand_voice: str = ""
    content_pillars: list[str] = Field(
        default_factory=list,
        description="3-5 recurring themes (e.g. Educational, BTS, Testimonials)",
    )
    hashtag_strategy: str = ""
    visual_style_notes: str = ""
    cta_strategy: str = ""
    competitor_urls: list[str] = Field(default_factory=list)


class CalendarConfig(BaseModel):
    """Full configuration for a calendar generation run."""

    brand: BrandProfile
    platforms: list[PlatformConfig]
    language: Language = Language.ENGLISH
    start_date: date = Field(default_factory=date.today)
    duration_days: int = Field(default=90, ge=7, le=365)
    repurpose_content: bool = True
    festivals: list[str] = Field(default_factory=list)
    special_campaigns: list[str] = Field(default_factory=list)
    output_format: OutputFormat = OutputFormat.EXCEL
    output_content: OutputContent = OutputContent.FULL
    kpi_targets: str = ""


class ContentEntry(BaseModel):
    """A single content piece in the calendar."""

    date: str
    day_of_week: str
    platform: str
    content_type: str
    content_pillar: str = ""
    topic: str
    hook: str = ""
    script: str = ""
    caption: str = ""
    hashtags: str = ""
    cta: str = ""
    editor_notes: str = ""
    editing_instructions: str = ""
    visual_references: str = ""
    repurposed_from: Optional[str] = None
    festival_or_event: str = ""
    campaign: str = ""
    status: str = "Draft"


class WeekPlan(BaseModel):
    """A week's worth of content entries."""

    week_number: int
    start_date: str
    end_date: str
    theme: str = ""
    entries: list[ContentEntry] = Field(default_factory=list)


class ContentCalendar(BaseModel):
    """The full generated content calendar."""

    brand_name: str
    industry: str
    language: str
    duration_days: int
    generated_date: str
    weeks: list[WeekPlan] = Field(default_factory=list)
    summary: str = ""
