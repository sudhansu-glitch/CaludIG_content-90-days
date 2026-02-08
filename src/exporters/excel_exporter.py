"""Export content calendar to Excel format."""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.models.schemas import ContentCalendar, OutputContent


# Column definitions per output content mode
COLUMNS_BASE = [
    ("Date", 14),
    ("Day", 12),
    ("Platform", 14),
    ("Content Type", 16),
    ("Content Pillar", 16),
    ("Topic", 30),
    ("Hook", 40),
    ("Script", 60),
    ("Caption", 50),
    ("Hashtags", 35),
    ("CTA", 30),
]

COLUMNS_EDITOR_NOTES = [
    ("Editor Notes", 50),
    ("Visual References", 40),
]

COLUMNS_EDITING_INSTRUCTIONS = [
    ("Editing Instructions", 60),
]

COLUMNS_META = [
    ("Repurposed From", 25),
    ("Festival/Event", 20),
    ("Campaign", 20),
    ("Status", 12),
]

# Platform color coding
PLATFORM_COLORS = {
    "instagram": "FFE1F5FE",  # Light blue
    "linkedin": "FFE8F5E9",  # Light green
    "twitter": "FFFFF3E0",  # Light orange
    "youtube": "FFFFEBEE",  # Light red
}


def _get_columns(output_content: OutputContent) -> list[tuple[str, int]]:
    """Get column definitions based on output content mode."""
    cols = list(COLUMNS_BASE)

    if output_content in (OutputContent.SCRIPTS_EDITOR_NOTES, OutputContent.FULL):
        cols.extend(COLUMNS_EDITOR_NOTES)

    if output_content in (
        OutputContent.SCRIPTS_EDITING_INSTRUCTIONS,
        OutputContent.FULL,
    ):
        cols.extend(COLUMNS_EDITING_INSTRUCTIONS)

    cols.extend(COLUMNS_META)
    return cols


def export_to_excel(
    calendar: ContentCalendar,
    output_path: Path,
    output_content: OutputContent = OutputContent.FULL,
) -> Path:
    """Export the calendar to an Excel file with formatting."""
    wb = Workbook()

    # --- Overview Sheet ---
    ws_overview = wb.active
    ws_overview.title = "Overview"
    _build_overview_sheet(ws_overview, calendar)

    # --- Calendar Sheet (all entries) ---
    ws_calendar = wb.create_sheet("Full Calendar")
    columns = _get_columns(output_content)
    _build_calendar_sheet(ws_calendar, calendar, columns, output_content)

    # --- Per-platform sheets ---
    platforms_seen: set[str] = set()
    for week in calendar.weeks:
        for entry in week.entries:
            platforms_seen.add(entry.platform.lower())

    for platform in sorted(platforms_seen):
        ws_platform = wb.create_sheet(platform.capitalize())
        _build_platform_sheet(
            ws_platform, calendar, platform, columns, output_content
        )

    # --- Weekly themes sheet ---
    ws_weeks = wb.create_sheet("Weekly Themes")
    _build_weekly_themes_sheet(ws_weeks, calendar)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(output_path))
    return output_path


def _build_overview_sheet(ws, calendar: ContentCalendar) -> None:
    """Build the overview/summary sheet."""
    title_font = Font(name="Arial", size=16, bold=True)
    header_font = Font(name="Arial", size=12, bold=True)
    body_font = Font(name="Arial", size=11)

    ws.merge_cells("A1:D1")
    ws["A1"] = f"{calendar.brand_name} — Content Calendar"
    ws["A1"].font = title_font

    info = [
        ("Industry", calendar.industry),
        ("Language", calendar.language),
        ("Duration", f"{calendar.duration_days} days"),
        ("Generated", calendar.generated_date),
        ("Total Weeks", str(len(calendar.weeks))),
        (
            "Total Content Pieces",
            str(sum(len(w.entries) for w in calendar.weeks)),
        ),
    ]

    for i, (label, value) in enumerate(info, start=3):
        ws[f"A{i}"] = label
        ws[f"A{i}"].font = header_font
        ws[f"B{i}"] = value
        ws[f"B{i}"].font = body_font

    # Summary
    summary_row = len(info) + 5
    ws[f"A{summary_row}"] = "Executive Summary"
    ws[f"A{summary_row}"].font = header_font
    ws.merge_cells(f"A{summary_row + 1}:D{summary_row + 5}")
    ws[f"A{summary_row + 1}"] = calendar.summary
    ws[f"A{summary_row + 1}"].font = body_font
    ws[f"A{summary_row + 1}"].alignment = Alignment(wrap_text=True, vertical="top")

    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 50


def _build_calendar_sheet(
    ws,
    calendar: ContentCalendar,
    columns: list[tuple[str, int]],
    output_content: OutputContent,
) -> None:
    """Build the full calendar sheet with all entries."""
    header_fill = PatternFill(start_color="FF1565C0", end_color="FF1565C0", fill_type="solid")
    header_font = Font(name="Arial", size=11, bold=True, color="FFFFFFFF")
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    # Headers
    for col_idx, (col_name, col_width) in enumerate(columns, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = thin_border
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[get_column_letter(col_idx)].width = col_width

    # Data rows
    row = 2
    for week in calendar.weeks:
        # Week separator row
        ws.merge_cells(
            start_row=row,
            start_column=1,
            end_row=row,
            end_column=len(columns),
        )
        ws.cell(
            row=row,
            column=1,
            value=f"Week {week.week_number}: {week.theme} ({week.start_date} → {week.end_date})",
        )
        ws.cell(row=row, column=1).font = Font(
            name="Arial", size=11, bold=True, color="FF1565C0"
        )
        ws.cell(row=row, column=1).fill = PatternFill(
            start_color="FFE3F2FD", end_color="FFE3F2FD", fill_type="solid"
        )
        row += 1

        for entry in week.entries:
            values = _entry_to_row(entry, output_content)
            platform_color = PLATFORM_COLORS.get(entry.platform.lower(), "FFFFFFFF")
            for col_idx, value in enumerate(values, start=1):
                cell = ws.cell(row=row, column=col_idx, value=value)
                cell.font = Font(name="Arial", size=10)
                cell.border = thin_border
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                cell.fill = PatternFill(
                    start_color=platform_color,
                    end_color=platform_color,
                    fill_type="solid",
                )
            row += 1

    ws.auto_filter.ref = f"A1:{get_column_letter(len(columns))}{row - 1}"
    ws.freeze_panes = "A2"


def _build_platform_sheet(
    ws,
    calendar: ContentCalendar,
    platform: str,
    columns: list[tuple[str, int]],
    output_content: OutputContent,
) -> None:
    """Build a sheet for a single platform."""
    header_fill = PatternFill(start_color="FF1565C0", end_color="FF1565C0", fill_type="solid")
    header_font = Font(name="Arial", size=11, bold=True, color="FFFFFFFF")
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    for col_idx, (col_name, col_width) in enumerate(columns, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = thin_border
        ws.column_dimensions[get_column_letter(col_idx)].width = col_width

    row = 2
    for week in calendar.weeks:
        for entry in week.entries:
            if entry.platform.lower() != platform:
                continue
            values = _entry_to_row(entry, output_content)
            for col_idx, value in enumerate(values, start=1):
                cell = ws.cell(row=row, column=col_idx, value=value)
                cell.font = Font(name="Arial", size=10)
                cell.border = thin_border
                cell.alignment = Alignment(wrap_text=True, vertical="top")
            row += 1

    ws.auto_filter.ref = f"A1:{get_column_letter(len(columns))}{row - 1}"
    ws.freeze_panes = "A2"


def _build_weekly_themes_sheet(ws, calendar: ContentCalendar) -> None:
    """Build a summary sheet of weekly themes."""
    header_font = Font(name="Arial", size=11, bold=True, color="FFFFFFFF")
    header_fill = PatternFill(start_color="FF1565C0", end_color="FF1565C0", fill_type="solid")

    headers = ["Week", "Dates", "Theme", "Total Posts"]
    widths = [10, 30, 50, 14]
    for col_idx, (h, w) in enumerate(zip(headers, widths), start=1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.font = header_font
        cell.fill = header_fill
        ws.column_dimensions[get_column_letter(col_idx)].width = w

    for i, week in enumerate(calendar.weeks, start=2):
        ws.cell(row=i, column=1, value=week.week_number)
        ws.cell(row=i, column=2, value=f"{week.start_date} → {week.end_date}")
        ws.cell(row=i, column=3, value=week.theme)
        ws.cell(row=i, column=4, value=len(week.entries))


def _entry_to_row(entry, output_content: OutputContent) -> list[str]:
    """Convert a ContentEntry to a list of cell values based on output content mode."""
    row = [
        entry.date,
        entry.day_of_week,
        entry.platform,
        entry.content_type,
        entry.content_pillar,
        entry.topic,
        entry.hook,
        entry.script,
        entry.caption,
        entry.hashtags,
        entry.cta,
    ]

    if output_content in (OutputContent.SCRIPTS_EDITOR_NOTES, OutputContent.FULL):
        row.append(entry.editor_notes)
        row.append(entry.visual_references)

    if output_content in (
        OutputContent.SCRIPTS_EDITING_INSTRUCTIONS,
        OutputContent.FULL,
    ):
        row.append(entry.editing_instructions)

    row.extend(
        [
            entry.repurposed_from or "",
            entry.festival_or_event,
            entry.campaign,
            entry.status,
        ]
    )

    return row
