"""CSV and PDF export generators for EcoLoop LCA analysis reports."""

import csv
import io
from datetime import datetime, timezone
from typing import Any, Dict

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


FOREST_GREEN = colors.HexColor("#124B38")
DEEP_GREEN = colors.HexColor("#0B3529")
PALE_SAGE = colors.HexColor("#EDF3ED")
SOFT_GREY = colors.HexColor("#E6EAE5")
TEXT_DARK = colors.HexColor("#25342D")
TEXT_MUTED = colors.HexColor("#77847C")


def generate_csv_export(analysis_result: Dict[str, Any]) -> str:
    """Serialize full LCA comparison results to CSV."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["EcoLoop - Sustainable Product Life-Cycle & Reuse Break-Even Report"])
    writer.writerow(["Generated UTC", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")])
    writer.writerow(["Functional Unit", analysis_result.get("functional_unit", "")])
    writer.writerow(
        [
            "Single-Use Product",
            analysis_result["single_use_product"]["name"],
            analysis_result["single_use_product"]["material"],
        ]
    )
    writer.writerow(
        [
            "Reusable Product",
            analysis_result["reusable_product"]["name"],
            analysis_result["reusable_product"]["material"],
        ]
    )
    writer.writerow([])

    writer.writerow(["ASSUMPTIONS"])
    for key, val in analysis_result["assumptions"].items():
        writer.writerow([key, val])
    writer.writerow([])

    writer.writerow(
        [
            "Metric",
            "Unit",
            "Single-Use Manufacturing",
            "Single-Use Transport",
            "Single-Use EOL",
            "Single-Use Total",
            "Single-Use Per Use",
            "Reusable Manufacturing",
            "Reusable Transport",
            "Reusable Washing",
            "Reusable EOL",
            "Reusable Total",
            "Reusable Per Use",
            "Savings",
            "Savings %",
            "Break-Even Uses",
        ]
    )

    for key in ("carbon", "energy", "water"):
        m = analysis_result["metrics"][key]
        be = analysis_result["break_even"][key]
        su = m["single_use"]
        re = m["reusable"]
        writer.writerow(
            [
                m["label"],
                m["unit"],
                su["manufacturing"],
                su["transportation"],
                su["end_of_life"],
                su["total"],
                su["per_use"],
                re["manufacturing"],
                re["transportation"],
                re["washing"],
                re["end_of_life"],
                re["total"],
                re["per_use"],
                m["savings"],
                m["savings_percentage"],
                be["break_even_uses"] if be["break_even_uses"] is not None else "Not achieved",
            ]
        )

    writer.writerow([])
    cost = analysis_result["cost"]
    writer.writerow(["ECONOMIC ANALYSIS (INR)"])
    writer.writerow(["Single-Use Total Cost (INR)", cost["single_use_total"]])
    writer.writerow(["Reusable Purchase Cost (INR)", cost["reusable_purchase_total"]])
    writer.writerow(["Reusable Washing Cost (INR)", cost["reusable_washing_total"]])
    writer.writerow(["Reusable Total Cost (INR)", cost["reusable_total"]])
    writer.writerow(["Cost Savings (INR)", cost["cost_savings"]])
    writer.writerow(
        [
            "Economic Break-Even Uses",
            cost["economic_break_even_uses"]
            if cost["economic_break_even_uses"] is not None
            else "Not achieved",
        ]
    )

    writer.writerow([])
    rec = analysis_result["recommendation"]
    writer.writerow(["RECOMMENDATION", rec["headline"]])
    writer.writerow(["Explanation", rec["summary"]])
    writer.writerow(
        [
            "Data Notice",
            analysis_result["transparency_notes"]["data_disclaimer"],
        ]
    )

    return output.getvalue()


def generate_pdf_export(analysis_result: Dict[str, Any]) -> bytes:
    """Render an executive academic PDF report via ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title="EcoLoop Life-Cycle Assessment Report",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "EcoTitle",
        parent=styles["Heading1"],
        fontName="Times-Bold",
        fontSize=20,
        textColor=FOREST_GREEN,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "EcoSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=TEXT_MUTED,
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "EcoSection",
        parent=styles["Heading2"],
        fontName="Times-Bold",
        fontSize=13,
        textColor=DEEP_GREEN,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "EcoBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=14,
        textColor=TEXT_DARK,
    )

    elements = []
    elements.append(Paragraph("EcoLoop — Life-Cycle & Reuse Break-Even Report", title_style))
    elements.append(
        Paragraph(
            f"Department of Computer Science and Engineering, BMSIT&M | Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            subtitle_style,
        )
    )

    su_prod = analysis_result["single_use_product"]
    re_prod = analysis_result["reusable_product"]
    assump = analysis_result["assumptions"]

    overview_data = [
        ["Comparison Parameter", "Details"],
        ["Functional Unit", analysis_result["functional_unit"]],
        ["Single-Use Product", f"{su_prod['name']} ({su_prod['material']})"],
        ["Reusable Product", f"{re_prod['name']} ({re_prod['material']})"],
        ["Scenario Tier", assump["scenario_tier"].title()],
        [
            "Washing Assumptions",
            (
                f"{assump['washing_method'].title()} wash | {assump['washing_frequency']}x/use | "
                f"{assump['water_per_wash']} L & {assump['energy_per_wash']} MJ per wash"
                if assump["washing_enabled"]
                else "No washing"
            ),
        ],
        [
            "Disposal & Litter Leakage",
            f"{assump['disposal_method'].title()} | {assump['litter_leakage_pct']}% litter leakage",
        ],
        ["Reusable Expected Lifetime", f"{assump['reusable_lifetime']} uses"],
    ]

    overview_table = Table(overview_data, colWidths=[5.2 * cm, 11.8 * cm])
    overview_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), FOREST_GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BACKGROUND", (0, 1), (-1, -1), PALE_SAGE),
                ("GRID", (0, 0), (-1, -1), 0.5, SOFT_GREY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(overview_table)

    elements.append(Paragraph("Environmental & Economic Impact Summary", section_style))
    metrics_rows = [
        [
            "Indicator",
            "Single-Use Total",
            "Reusable Total",
            "Net Savings",
            "Break-Even",
        ]
    ]
    for key in ("carbon", "energy", "water"):
        m = analysis_result["metrics"][key]
        be = analysis_result["break_even"][key]
        be_str = (
            f"{be['break_even_uses']} uses"
            if be["break_even_uses"] is not None
            else "Not achieved"
        )
        metrics_rows.append(
            [
                f"{m['label']} ({m['unit']})",
                f"{m['single_use']['total']:.3f}",
                f"{m['reusable']['total']:.3f}",
                f"{m['savings']:.3f} ({m['savings_percentage']:.1f}%)",
                be_str,
            ]
        )

    cost = analysis_result["cost"]
    econ_be = (
        f"{cost['economic_break_even_uses']} uses"
        if cost["economic_break_even_uses"] is not None
        else "Not achieved"
    )
    metrics_rows.append(
        [
            "Estimated Cost (INR)",
            f"INR {cost['single_use_total']:.2f}",
            f"INR {cost['reusable_total']:.2f}",
            f"INR {cost['cost_savings']:.2f} ({cost['cost_savings_percentage']:.1f}%)",
            econ_be,
        ]
    )

    metrics_table = Table(
        metrics_rows,
        colWidths=[4.8 * cm, 2.8 * cm, 2.8 * cm, 3.8 * cm, 2.8 * cm],
    )
    metrics_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), DEEP_GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE_SAGE]),
                ("GRID", (0, 0), (-1, -1), 0.5, SOFT_GREY),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(metrics_table)

    rec = analysis_result["recommendation"]
    elements.append(Paragraph("Deterministic Recommendation", section_style))
    elements.append(Paragraph(f"<b>{rec['headline']}</b>", body_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(rec["summary"], body_style))

    elements.append(Paragraph("Data Sources & Methodological Limitations", section_style))
    elements.append(
        Paragraph(
            analysis_result["transparency_notes"]["data_disclaimer"]
            + " Environmental metrics (CO2e, Energy, Water) and financial costs are reported "
            "independently in alignment with ISO 14040/14044 principles. References consulted: "
            "Bisinella et al. (2018), Edwards & Fry (2011), ISO 14040:2006, ISO 14044:2006, "
            "and Summa et al. (2026).",
            body_style,
        )
    )

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
