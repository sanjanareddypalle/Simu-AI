"""PDF (ReportLab) and JSON performance report generation."""

from __future__ import annotations

import io
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_pdf_report(report_data: dict[str, Any]) -> bytes:
    """Render a clean enterprise-styled PDF simulation performance report."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"SimuVerse AI Report - {report_data.get('scenario_title', 'Simulation')}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SimuTitle", parent=styles["Heading1"], textColor=colors.HexColor("#0F172A"), fontSize=20, spaceAfter=6
    )
    h2_style = ParagraphStyle(
        "SimuH2", parent=styles["Heading2"], textColor=colors.HexColor("#1D4ED8"), fontSize=13, spaceBefore=12, spaceAfter=4
    )
    body_style = ParagraphStyle(
        "SimuBody", parent=styles["BodyText"], textColor=colors.HexColor("#1E293B"), fontSize=9.5, leading=13.5
    )
    disclaimer_style = ParagraphStyle(
        "SimuDisclaimer", parent=styles["BodyText"], textColor=colors.HexColor("#475569"), fontSize=8, leading=11
    )

    elements: list[Any] = [
        Paragraph("SimuVerse AI — Simulation Performance Report", title_style),
        Paragraph(f"<b>Scenario:</b> {_esc(report_data.get('scenario_title', 'N/A'))}", body_style),
        Paragraph(
            f"<b>Learner:</b> {_esc(report_data.get('learner_name', 'N/A'))} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Branch:</b> {_esc(report_data.get('active_branch', 'N/A'))} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Mode:</b> {_esc(str(report_data.get('generation_mode', 'demo')).upper())}",
            body_style,
        ),
        Spacer(1, 10),
    ]

    score = float(report_data.get("overall_score", 0.0))
    kpi_data = [
        ["Overall Score", "Turns Completed", "Objectives Met", "Final Difficulty"],
        [
            f"{score:.1f} / 100",
            str(report_data.get("turns_completed", 0)),
            f"{report_data.get('objectives_met', 0)} / {report_data.get('objectives_total', 0)}",
            str(report_data.get("final_difficulty", "Intermediate")),
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[1.75 * inch] * 4)
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#F1F5F9")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 12),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.extend([kpi_table, Paragraph("Executive Summary", h2_style), Paragraph(_esc(report_data.get("executive_summary", "")), body_style)])

    dims = report_data.get("dimension_scores") or {}
    if dims:
        elements.append(Paragraph("Competency Breakdown", h2_style))
        dim_rows = [["Competency Dimension", "Score (0-100)", "Weight"]]
        weights = report_data.get("dimension_weights") or {}
        for k, v in dims.items():
            dim_rows.append([k.replace("_", " ").title(), f"{float(v):.1f}", f"{float(weights.get(k, 0.0)) * 100:.0f}%"])
        t = Table(dim_rows, colWidths=[3.5 * inch, 1.75 * inch, 1.75 * inch])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1D4ED8")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(t)

    for section_title, key in [
        ("Key Strengths & Good Decisions", "good_decisions"),
        ("Areas for Improvement", "poor_decisions"),
        ("Alternative Approaches", "alternative_approaches"),
        ("Personalized Improvement Plan", "improvement_plan"),
        ("Recommended Next Simulations", "recommended_simulations"),
    ]:
        items = report_data.get(key) or []
        if items:
            elements.append(Paragraph(section_title, h2_style))
            for item in items:
                elements.append(Paragraph(f"• {_esc(str(item))}", body_style))

    elements.append(Spacer(1, 14))
    disclaimer = report_data.get(
        "disclaimer",
        "AI-generated educational feedback only. Scores are not professionally validated certifications or automated employment decisions.",
    )
    elements.append(Paragraph(f"<b>Disclaimer:</b> {_esc(disclaimer)}", disclaimer_style))

    doc.build(elements)
    return buffer.getvalue()


def _esc(text: str) -> str:
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
