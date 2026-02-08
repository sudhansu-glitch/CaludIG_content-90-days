# Content Calendar Generator

Generate 90-day (or custom duration) content calendars for brands using the Claude API. Supports multiple platforms, languages, content formats, and output permutations.

## Features

- **Multi-platform**: Instagram, LinkedIn, Twitter/X, YouTube
- **Multi-language**: English, Hindi, Hinglish
- **Content repurposing**: Automatically adapts content across platforms
- **Festival/event awareness**: Plans content around Indian and global festivals
- **Configurable output**:
  - Format: Excel (`.xlsx`) or PDF
  - Content: Scripts only / Scripts + Editor Notes / Scripts + Editing Instructions / Full
- **Per-platform sheets** in Excel with color-coded rows
- **Week-by-week generation** with coherent weekly themes
- **Interactive CLI** or JSON config file input

## Setup

```bash
# Clone the repo
git clone <repo-url>
cd CaludIG_content-90-days

# Install dependencies
pip install -r requirements.txt

# Set your API key
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

## Usage

### Interactive Mode (guided prompts)
```bash
python main.py
```

### From Config File
```bash
python main.py --config config/sample_config.json
```

### Quick CLI Mode
```bash
python main.py \
  --brand "TechVibe" \
  --industry "EdTech" \
  --language hinglish \
  --format excel \
  --content full \
  --duration 90
```

### Save Config for Reuse
```bash
python main.py --save-config config/my_brand.json
```

### All CLI Options
```
--config, -c       Path to JSON config file
--brand, -b        Brand name
--industry, -i     Industry
--language, -l     Language: english, hindi, hinglish
--format, -f       Output format: excel, pdf
--content          Output content: scripts_only, scripts_editor_notes,
                   scripts_editing_instructions, full
--duration, -d     Duration in days (default: 90)
--output-dir, -o   Output directory (default: output/)
--save-config      Save config to JSON for reuse
--api-key          Anthropic API key (or set ANTHROPIC_API_KEY env var)
--model, -m        Claude model to use (default: claude-sonnet-4-20250514)
```

## Config File Format

See `config/sample_config.json` for a complete example. Key sections:

```json
{
  "brand": {
    "brand_name": "...",
    "industry": "...",
    "urls": [],
    "target_audience": "...",
    "brand_voice": "...",
    "content_pillars": ["Educational", "BTS", "Product", "Testimonials"],
    "hashtag_strategy": "...",
    "visual_style_notes": "...",
    "cta_strategy": "...",
    "competitor_urls": []
  },
  "platforms": [
    {"platform": "instagram", "posts_per_week": 5, "content_types": ["reel", "carousel"]},
    {"platform": "linkedin", "posts_per_week": 3},
    {"platform": "twitter", "posts_per_week": 7},
    {"platform": "youtube", "posts_per_week": 2}
  ],
  "language": "hinglish",
  "duration_days": 90,
  "repurpose_content": true,
  "festivals": ["Diwali", "Holi", "Christmas"],
  "special_campaigns": ["Product Launch Week"],
  "output_format": "excel",
  "output_content": "full"
}
```

## Output Content Permutations

| Mode | What's Included |
|------|----------------|
| `scripts_only` | Topic, Hook, Script, Caption, Hashtags, CTA |
| `scripts_editor_notes` | Above + Editor Notes, Visual References |
| `scripts_editing_instructions` | Scripts + Editing Instructions (cuts, transitions, music) |
| `full` | Everything: Scripts + Editor Notes + Editing Instructions |

## Project Structure

```
├── main.py                          # CLI entry point
├── config/
│   └── sample_config.json           # Example configuration
├── src/
│   ├── models/
│   │   └── schemas.py               # Pydantic data models
│   ├── generators/
│   │   ├── calendar_generator.py    # Core generation logic (Claude API)
│   │   └── config_loader.py         # Config loading & interactive prompts
│   ├── exporters/
│   │   ├── excel_exporter.py        # Excel output with formatting
│   │   └── pdf_exporter.py          # PDF output with formatting
│   └── prompts/
│       └── system_prompts.py        # Claude system & user prompts
├── output/                          # Generated calendars go here
├── requirements.txt
├── .env.example
└── .gitignore
```

## System Prompt Customization

The system prompt is in `src/prompts/system_prompts.py`. You can modify it to:
- Change the content generation style
- Add industry-specific rules
- Adjust the JSON output schema
- Add more platform-specific guidelines
