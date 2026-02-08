"""Export content calendar to PDF format."""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

from src.models.schemas import ContentCalendar, OutputContent


PLATFORM_COLORS = {
    "instagram": colors.HexColor("#E3F2FD"),
    "linkedin": colors.HexColor("#E8F5E9"),
    "twitter": colors.HexColor("#FFF3E0"),
    "youtube": colors.HexColor("#FFEBEE"),
}


def export_to_pdf(
    calendar: ContentCalendar,
    output_path: Path,
    output_content: OutputContent = OutputContent.FULL,
) -> Path:
    """Export the calendar to a PDF file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CalendarTitle",
        parent=styles["Title"],
        fontSize=20,
        spaceAfter=10,
    )
    subtitle_style = ParagraphStyle(
        "CalendarSubtitle",
        parent=styles["Normal"],
        fontSize=12,
        textColor=colors.gray,
        spaceAfter=20,
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=colors.HexColor("#1565C0"),
        spaceBefore=15,
        spaceAfter=8,
    )
    cell_style = ParagraphStyle(
        "CellStyle",
        parent=styles["Normal"],
        fontSize=7,
        leading=9,
    )
    summary_style = ParagraphStyle(
        "SummaryStyle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        spaceAfter=20,
    )

    elements: list = []

    # --- Title Page ---
    elements.append(Spacer(1, 1 * inch))
    elements.append(
        Paragraph(f"{calendar.brand_name} — 90-Day Content Calendar", title_style)
    )
    elements.append(
        Paragraph(
            f"Industry: {calendar.industry} | Language: {calendar.language} | "
            f"Generated: {calendar.generated_date}",
            subtitle_style,
        )
    )
    total_entries = sum(len(w.entries) for w in calendar.weeks)
    elements.append(
        Paragraph(
            f"Total Weeks: {len(calendar.weeks)} | Total Content Pieces: {total_entries}",
            subtitle_style,
        )
    )

    if calendar.summary:
        elements.append(Spacer(1, 0.3 * inch))
        elements.append(Paragraph("Executive Summary", section_style))
        elements.append(Paragraph(calendar.summary, summary_style))

    elements.append(PageBreak())

    # --- Weekly Themes Overview ---
    elements.append(Paragraph("Weekly Themes Overview", section_style))
    theme_data = [["Week", "Dates", "Theme", "Posts"]]
    for week in calendar.weeks:
        theme_data.append(
            [
                str(week.week_number),
                f"{week.start_date} to {week.end_date}",
                week.theme[:80],
                str(len(week.entries)),
            ]
        )

    theme_table = Table(theme_data, colWidths=[40, 140, 400, 50])
    theme_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1565C0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F5F5")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elements.append(theme_table)
    elements.append(PageBreak())

    # --- Weekly Detail Pages ---
    for week in calendar.weeks:
        elements.append(
            Paragraph(
                f"Week {week.week_number}: {week.theme} "
                f"({week.start_date} to {week.end_date})",
                section_style,
            )
        )

        headers = _get_pdf_headers(output_content)
        col_widths = _get_pdf_col_widths(output_content)
        table_data = [headers]

        for entry in week.entries:
            row = _entry_to_pdf_row(entry, output_content, cell_style)
            table_data.append(row)

        if len(table_data) > 1:
            table = Table(table_data, colWidths=col_widths, repeatRows=1)
            style_commands = [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1565C0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 7),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]

            # Color-code rows by platform
            for row_idx, entry in enumerate(week.entries, start=1):
                bg = PLATFORM_COLORS.get(entry.platform.lower(), colors.white)
                style_commands.append(
                    ("BACKGROUND", (0, row_idx), (-1, row_idx), bg)
                )

            table.setStyle(TableStyle(style_commands))
            elements.append(table)
        else:
            elements.append(
                Paragraph("<i>No entries for this week.</i>", cell_style)
            )

        elements.append(PageBreak())

    doc.build(elements)
    return output_path


def _get_pdf_headers(output_content: OutputContent) -> list[str]:
    """Get PDF table headers based on output content mode."""
    headers = [
        "Date",
        "Platform",
        "Type",
        "Topic",
        "Hook",
        "Script",
        "Caption",
        "CTA",
    ]
    if output_content in (OutputContent.SCRIPTS_EDITOR_NOTES, OutputContent.FULL):
        headers.append("Editor Notes")
    if output_content in (
        OutputContent.SCRIPTS_EDITING_INSTRUCTIONS,
        OutputContent.FULL,
    ):
        headers.append("Editing Instr.")
    headers.append("Event")
    return headers


def _get_pdf_col_widths(output_content: OutputContent) -> list[float]:
    """Get column widths for PDF table."""
    # Base columns
    widths = [50, 55, 50, 80, 90, 120, 90, 60]

    if output_content == OutputContent.SCRIPTS_ONLY:
        widths.append(50)  # Event
    elif output_content == OutputContent.SCRIPTS_EDITOR_NOTES:
        widths = [50, 50, 45, 70, 80, 100, 80, 55, 90, 45]
    elif output_content == OutputContent.SCRIPTS_EDITING_INSTRUCTIONS:
        widths = [50, 50, 45, 70, 80, 100, 80, 55, 90, 45]
    elif output_content == OutputContent.FULL:
        widths = [45, 45, 40, 65, 70, 95, 70, 50, 80, 80, 40]

    return widths


def _entry_to_pdf_row(entry, output_content: OutputContent, style) -> list:
    """Convert entry to a list of Paragraph objects for the PDF table."""

    def p(text: str, max_len: int = 200) -> Paragraph:
        clean = (text or "")[:max_len].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return Paragraph(clean, style)

    row = [
        p(f"{entry.date}\n{entry.day_of_week}", 30),
        p(entry.platform, 20),
        p(entry.content_type, 20),
        p(entry.topic, 120),
        p(entry.hook, 200),
        p(entry.script, 500),
        p(entry.caption, 300),
        p(entry.cta, 100),
    ]

    if output_content in (OutputContent.SCRIPTS_EDITOR_NOTES, OutputContent.FULL):
        row.append(p(entry.editor_notes, 300))

    if output_content in (
        OutputContent.SCRIPTS_EDITING_INSTRUCTIONS,
        OutputContent.FULL,
    ):
        row.append(p(entry.editing_instructions, 300))

    row.append(p(entry.festival_or_event or entry.campaign, 60))
    return row
