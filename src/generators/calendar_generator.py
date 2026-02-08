"""Core calendar generation logic using Claude API."""

from __future__ import annotations

import json
import re
from datetime import date, timedelta
from typing import Optional

import anthropic
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.models.schemas import (
    CalendarConfig,
    ContentCalendar,
    ContentEntry,
    PlatformConfig,
    WeekPlan,
)
from src.prompts.system_prompts import (
    get_calendar_system_prompt,
    get_summary_prompt,
    get_week_generation_prompt,
)

console = Console()


class CalendarGenerator:
    """Generates content calendars using the Claude API."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def generate(self, config: CalendarConfig) -> ContentCalendar:
        """Generate a full content calendar based on the provided configuration."""
        weeks = self._compute_weeks(config.start_date, config.duration_days)
        festival_map = self._map_festivals_to_weeks(config.festivals, weeks)
        platforms_desc = self._build_platforms_description(config.platforms)

        calendar = ContentCalendar(
            brand_name=config.brand.brand_name,
            industry=config.brand.industry,
            language=config.language.value,
            duration_days=config.duration_days,
            generated_date=date.today().isoformat(),
            weeks=[],
            summary="",
        )

        previous_summary = ""

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task(
                f"Generating {len(weeks)}-week calendar...", total=len(weeks)
            )

            for i, (week_start, week_end) in enumerate(weeks, start=1):
                progress.update(
                    task, description=f"Generating Week {i}/{len(weeks)}..."
                )

                week_festivals = festival_map.get(i, [])

                week_plan = self._generate_week(
                    config=config,
                    week_number=i,
                    week_start=week_start,
                    week_end=week_end,
                    festivals=week_festivals,
                    platforms_desc=platforms_desc,
                    previous_summary=previous_summary,
                )

                calendar.weeks.append(week_plan)
                previous_summary = (
                    f"Week {i} theme: {week_plan.theme}. "
                    f"Covered: {', '.join(e.topic for e in week_plan.entries[:3])}..."
                )

                progress.advance(task)

        # Generate summary
        console.print("[bold]Generating calendar summary...[/bold]")
        calendar.summary = self._generate_summary(config, calendar)

        return calendar

    def _generate_week(
        self,
        config: CalendarConfig,
        week_number: int,
        week_start: date,
        week_end: date,
        festivals: list[str],
        platforms_desc: str,
        previous_summary: str,
    ) -> WeekPlan:
        """Generate content for a single week via Claude API."""
        prompt = get_week_generation_prompt(
            brand_name=config.brand.brand_name,
            industry=config.brand.industry,
            brand_voice=config.brand.brand_voice,
            target_audience=config.brand.target_audience,
            content_pillars=config.brand.content_pillars,
            platforms_config=platforms_desc,
            language=config.language.value,
            week_number=week_number,
            week_start=week_start.isoformat(),
            week_end=week_end.isoformat(),
            festivals=festivals,
            campaigns=config.special_campaigns,
            repurpose=config.repurpose_content,
            hashtag_strategy=config.brand.hashtag_strategy,
            visual_style=config.brand.visual_style_notes,
            cta_strategy=config.brand.cta_strategy,
            output_content=config.output_content.value,
            previous_week_summary=previous_summary,
        )

        response = self._call_claude(prompt)
        return self._parse_week_response(response, week_number, week_start, week_end)

    def _call_claude(self, user_prompt: str, max_tokens: int = 8192) -> str:
        """Make a Claude API call."""
        message = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=get_calendar_system_prompt(),
            messages=[{"role": "user", "content": user_prompt}],
        )
        return message.content[0].text

    def _parse_week_response(
        self,
        response: str,
        week_number: int,
        week_start: date,
        week_end: date,
    ) -> WeekPlan:
        """Parse Claude's JSON response into a WeekPlan."""
        try:
            # Try to extract JSON from the response
            json_match = re.search(r"\{[\s\S]*\}", response)
            if not json_match:
                raise ValueError("No JSON object found in response")

            data = json.loads(json_match.group())

            entries = []
            for entry_data in data.get("entries", []):
                entries.append(
                    ContentEntry(
                        date=entry_data.get("date", ""),
                        day_of_week=entry_data.get("day_of_week", ""),
                        platform=entry_data.get("platform", ""),
                        content_type=entry_data.get("content_type", ""),
                        content_pillar=entry_data.get("content_pillar", ""),
                        topic=entry_data.get("topic", ""),
                        hook=entry_data.get("hook", ""),
                        script=entry_data.get("script", ""),
                        caption=entry_data.get("caption", ""),
                        hashtags=entry_data.get("hashtags", ""),
                        cta=entry_data.get("cta", ""),
                        editor_notes=entry_data.get("editor_notes", ""),
                        editing_instructions=entry_data.get(
                            "editing_instructions", ""
                        ),
                        visual_references=entry_data.get("visual_references", ""),
                        repurposed_from=entry_data.get("repurposed_from"),
                        festival_or_event=entry_data.get("festival_or_event", ""),
                        campaign=entry_data.get("campaign", ""),
                        status=entry_data.get("status", "Draft"),
                    )
                )

            return WeekPlan(
                week_number=data.get("week_number", week_number),
                start_date=data.get("start_date", week_start.isoformat()),
                end_date=data.get("end_date", week_end.isoformat()),
                theme=data.get("theme", ""),
                entries=entries,
            )

        except (json.JSONDecodeError, ValueError) as e:
            console.print(
                f"[yellow]Warning: Failed to parse week {week_number} response: {e}. "
                f"Creating empty week plan.[/yellow]"
            )
            return WeekPlan(
                week_number=week_number,
                start_date=week_start.isoformat(),
                end_date=week_end.isoformat(),
                theme="(Generation error - retry recommended)",
                entries=[],
            )

    def _generate_summary(
        self, config: CalendarConfig, calendar: ContentCalendar
    ) -> str:
        """Generate an executive summary of the calendar."""
        # Build a compact representation for the summary prompt
        compact = {
            "total_weeks": len(calendar.weeks),
            "platforms": [p.platform.value for p in config.platforms],
            "total_entries": sum(len(w.entries) for w in calendar.weeks),
            "weekly_themes": [w.theme for w in calendar.weeks],
        }
        prompt = get_summary_prompt(
            config.brand.brand_name, json.dumps(compact, indent=2)
        )
        return self._call_claude(prompt, max_tokens=1024)

    @staticmethod
    def _compute_weeks(start: date, duration_days: int) -> list[tuple[date, date]]:
        """Split the duration into Monday-Sunday weeks."""
        weeks = []
        current = start
        end = start + timedelta(days=duration_days - 1)

        while current <= end:
            # End of this week = next Sunday or the calendar end date
            days_until_sunday = 6 - current.weekday()
            week_end = min(current + timedelta(days=days_until_sunday), end)
            weeks.append((current, week_end))
            current = week_end + timedelta(days=1)

        return weeks

    @staticmethod
    def _map_festivals_to_weeks(
        festivals: list[str], weeks: list[tuple[date, date]]
    ) -> dict[int, list[str]]:
        """Map festival names to their week numbers.

        Festivals are passed as free-text strings (e.g. "Diwali", "Christmas").
        Since we don't know exact dates, we distribute them evenly or let the
        LLM handle date awareness. This returns an empty map — the LLM uses
        its own knowledge of festival dates.
        """
        # For now, spread festivals across all weeks so the LLM can decide
        # which are relevant for each week's date range.
        if not festivals:
            return {}
        result: dict[int, list[str]] = {}
        for i in range(1, len(weeks) + 1):
            result[i] = festivals  # LLM filters by actual date
        return result

    @staticmethod
    def _build_platforms_description(platforms: list[PlatformConfig]) -> str:
        """Build a human-readable description of platform configs."""
        lines = []
        for p in platforms:
            types = ", ".join(ct.value for ct in p.content_types) or "all types"
            lines.append(
                f"- {p.platform.value.upper()}: {p.posts_per_week} posts/week "
                f"(content types: {types})"
            )
        return "\n".join(lines)
