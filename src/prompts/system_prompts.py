"""System prompts for Claude API content generation."""


def get_calendar_system_prompt() -> str:
    return """You are an expert social media strategist and content calendar creator. You create detailed, platform-specific content calendars for brands.

Your expertise includes:
- Platform-specific best practices (Instagram, LinkedIn, Twitter/X, YouTube)
- Content repurposing strategies across platforms
- Festival and event-based marketing for Indian and global markets
- Multilingual content creation (English, Hindi, Hinglish)
- Hook writing, scriptwriting, and caption crafting
- Understanding content pillars and brand voice consistency

Rules:
1. Every piece of content must align with the brand voice provided.
2. Content pillars should be distributed evenly across the calendar.
3. Festival/event content should be planned 2-3 days before the actual date.
4. Repurposed content must be adapted to suit each platform's format and audience.
5. Hooks must be attention-grabbing and platform-appropriate.
6. Scripts should include clear structure: Hook → Body → CTA.
7. Editor notes should be actionable and specific.
8. Editing instructions should reference specific techniques (cuts, transitions, text overlays, etc.).
9. Hashtags should mix branded, trending, and niche tags.
10. Each week should have a coherent theme tying the content together.

Output your response as valid JSON only. No markdown, no explanation outside the JSON."""


def get_week_generation_prompt(
    brand_name: str,
    industry: str,
    brand_voice: str,
    target_audience: str,
    content_pillars: list[str],
    platforms_config: str,
    language: str,
    week_number: int,
    week_start: str,
    week_end: str,
    festivals: list[str],
    campaigns: list[str],
    repurpose: bool,
    hashtag_strategy: str,
    visual_style: str,
    cta_strategy: str,
    output_content: str,
    previous_week_summary: str = "",
) -> str:
    """Build the user prompt for generating one week of content."""

    pillars_str = ", ".join(content_pillars) if content_pillars else "General"
    festivals_str = ", ".join(festivals) if festivals else "None this week"
    campaigns_str = ", ".join(campaigns) if campaigns else "None"

    include_editor_notes = output_content in ("scripts_editor_notes", "full")
    include_editing_instructions = output_content in (
        "scripts_editing_instructions",
        "full",
    )

    content_fields = """
    "topic": "Content topic/title",
    "hook": "Attention-grabbing opening line",
    "script": "Full script with Hook → Body → CTA structure",
    "caption": "Platform-optimized caption",
    "hashtags": "Relevant hashtags",
    "cta": "Call to action" """

    if include_editor_notes:
        content_fields += """,
    "editor_notes": "Specific notes for the content editor (visual style, mood, references)" """

    if include_editing_instructions:
        content_fields += """,
    "editing_instructions": "Detailed editing instructions (cuts, transitions, text overlays, music suggestions, timing)" """

    content_fields += """,
    "visual_references": "Description of visual style/mood for this piece" """

    repurpose_instruction = ""
    if repurpose:
        repurpose_instruction = """
REPURPOSING: For content that can work across platforms, create the primary version first,
then adapt it for other platforms. Mark repurposed content with "repurposed_from": "platform - topic".
Adapt format, length, tone, and structure to fit each target platform. Do NOT just copy-paste."""

    prompt = f"""Generate Week {week_number} content calendar for:

BRAND: {brand_name}
INDUSTRY: {industry}
BRAND VOICE: {brand_voice}
TARGET AUDIENCE: {target_audience}
CONTENT PILLARS: {pillars_str}
LANGUAGE: {language} (all scripts, captions, and hooks must be in this language)
WEEK: {week_start} to {week_end}

PLATFORM CONFIGURATION:
{platforms_config}

FESTIVALS/EVENTS THIS WEEK: {festivals_str}
ACTIVE CAMPAIGNS: {campaigns_str}
HASHTAG STRATEGY: {hashtag_strategy}
VISUAL STYLE: {visual_style}
CTA STRATEGY: {cta_strategy}
{repurpose_instruction}

{f'PREVIOUS WEEK CONTEXT: {previous_week_summary}' if previous_week_summary else ''}

Return a JSON object with this exact structure:
{{
  "week_number": {week_number},
  "start_date": "{week_start}",
  "end_date": "{week_end}",
  "theme": "Overall weekly theme",
  "entries": [
    {{
      "date": "YYYY-MM-DD",
      "day_of_week": "Monday",
      "platform": "instagram",
      "content_type": "reel",
      "content_pillar": "Educational",
      {content_fields},
      "repurposed_from": null,
      "festival_or_event": "",
      "campaign": "",
      "status": "Draft"
    }}
  ]
}}

Generate entries for EVERY scheduled post across ALL platforms for this week.
Ensure variety in content types within each platform.
Distribute content pillars evenly.
If a festival falls this week, create themed content 1-2 days before it."""

    return prompt


def get_summary_prompt(brand_name: str, calendar_json: str) -> str:
    """Prompt to generate a calendar summary/overview."""
    return f"""Analyze the following 90-day content calendar for {brand_name} and provide a brief executive summary (3-5 sentences) covering:
- Total content pieces by platform
- Key themes and content pillars covered
- Festival/event coverage
- Repurposing strategy used

Calendar data:
{calendar_json}

Return only the summary text, no JSON."""
