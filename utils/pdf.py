"""
PDF report generation utilities using ReportLab.
"""

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=10,
    ))
    styles.add(ParagraphStyle(
        name="ReportSubtitle",
        parent=styles["Normal"],
        fontSize=11,
        textColor=colors.HexColor("#64748b"),
        spaceAfter=20,
    ))
    styles.add(ParagraphStyle(
        name="SectionHeader",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=colors.HexColor("#4f46e5"),
        spaceAfter=8,
        spaceBefore=16,
    ))
    return styles


def generate_pdf_report(title, subtitle, sections):
    """Generate a PDF report.
    sections: list of dicts with 'heading' and 'table' keys.
    table: dict with 'headers' (list) and 'rows' (list of lists).
    Returns PDF bytes.
    """
    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=A4,
                           topMargin=0.75 * inch, bottomMargin=0.75 * inch,
                           leftMargin=0.75 * inch, rightMargin=0.75 * inch)
    styles = _styles()
    story = []

    story.append(Paragraph(title, styles["ReportTitle"]))
    story.append(Paragraph(subtitle, styles["ReportSubtitle"]))
    story.append(Spacer(1, 12))

    for section in sections:
        story.append(Paragraph(section["heading"], styles["SectionHeader"]))
        table_data = section["table"]
        if not table_data["rows"]:
            story.append(Paragraph("<i>No data available.</i>", styles["Normal"]))
            story.append(Spacer(1, 8))
            continue
        data = [table_data["headers"]] + table_data["rows"]
        col_count = len(table_data["headers"])
        col_width = (A4[0] - 1.5 * inch) / col_count
        tbl = Table(data, colWidths=[col_width] * col_count)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("FONTSIZE", (0, 1), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#f8fafc")]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 16))

    doc.build(story)
    output.seek(0)
    return output.getvalue()
