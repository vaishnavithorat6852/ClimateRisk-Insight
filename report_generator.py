import io

from datetime import datetime

from reportlab.lib.pagesizes import letter

from reportlab.lib import colors

from reportlab.lib.units import inch

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def generate_pdf_report(data):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
    )
    story = []
    styles = getSampleStyleSheet()
    c_primary = colors.HexColor("#0B192C")
    c_accent_green = colors.HexColor("#10B981")
    c_accent_blue = colors.HexColor("#3B82F6")
    c_gray = colors.HexColor("#475569")
    c_light_bg = colors.HexColor("#F8FAFC")
    c_border = colors.HexColor("#E2E8F0")
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=28,
        textColor=c_primary,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=11,
        leading=15,
        textColor=c_gray,
        spaceAfter=15,
    )
    h1_style = ParagraphStyle(
        "DocH1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=c_primary,
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "DocBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=c_gray,
        spaceAfter=6,
    )
    table_text_style = ParagraphStyle(
        "TableText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#334155"),
    )
    table_header_style = ParagraphStyle(
        "TableHeader",
        parent=table_text_style,
        fontName="Helvetica-Bold",
        textColor=colors.white,
    )
    story.append(Paragraph("ClimateRisk Insight", title_style))
    story.append(
        Paragraph(
            f"AI-Powered Climate Financial Risk Assessment | Generated on {datetime.now().strftime('%B %d, %Y')}",
            subtitle_style,
        )
    )
    story.append(Spacer(1, 10))
    revenue_val = data.get("revenue", 0)
    rev_formatted = (
        f"INR {revenue_val:,.2f}" if revenue_val >= 1000 else f"INR {revenue_val}"
    )
    weather_city = data.get("weather_city", "N/A")
    weather_temp = (
        f"{data.get('weather_temp')}°C"
        if data.get("weather_temp") is not None
        else "N/A"
    )
    weather_precip = (
        f"{data.get('weather_precipitation')} mm"
        if data.get("weather_precipitation") is not None
        else "N/A"
    )
    weather_wind = (
        f"{data.get('weather_wind_speed')} km/h"
        if data.get("weather_wind_speed") is not None
        else "N/A"
    )
    weather_hum = (
        f"{data.get('weather_humidity')}%"
        if data.get("weather_humidity") is not None
        else "N/A"
    )
    weather_summary = f"{weather_city} ({weather_temp}, Wind: {weather_wind})"
    profile_data = [
        [
            Paragraph("<b>Company Name:</b>", table_text_style),
            Paragraph(data.get("company_name", "N/A"), table_text_style),
            Paragraph("<b>Industry Classification:</b>", table_text_style),
            Paragraph(data.get("industry", "N/A"), table_text_style),
        ],
        [
            Paragraph("<b>Location Context:</b>", table_text_style),
            Paragraph(data.get("location", "N/A"), table_text_style),
            Paragraph("<b>Annual Revenue:</b>", table_text_style),
            Paragraph(rev_formatted, table_text_style),
        ],
        [
            Paragraph("<b>Renewable Energy Usage:</b>", table_text_style),
            Paragraph(f"{data.get('renewable_energy', 0)}%", table_text_style),
            Paragraph("<b>Evaluation Date:</b>", table_text_style),
            Paragraph(str(data.get("created_at", "N/A"))[:19], table_text_style),
        ],
        [
            Paragraph("<b>Weather Environment:</b>", table_text_style),
            Paragraph(weather_summary, table_text_style),
            Paragraph("<b>Relative Humidity / Rain:</b>", table_text_style),
            Paragraph(f"{weather_hum} / {weather_precip}", table_text_style),
        ],
    ]
    profile_table = Table(
        profile_data, colWidths=[1.5 * inch, 2.0 * inch, 1.5 * inch, 2.0 * inch]
    )
    profile_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), c_light_bg),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TEXTCOLOR", (0, 0), (-1, -1), c_gray),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, c_border),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border),
            ]
        )
    )
    story.append(Paragraph("1. Corporate Asset & Operational Profile", h1_style))
    story.append(profile_table)
    story.append(Spacer(1, 15))
    story.append(Paragraph("2. Climate Risk & Sustainability Valuation", h1_style))
    gsi_score = data.get("gsi_score", 0)
    risk_cat = data.get("risk_category", "Low Risk")
    risk_score = data.get("climate_score", 0)
    val_desc = (
        "This section highlights key indices. The <b>Climate Risk Score</b> assesses physical and transition exposures. "
        "The <b>Green Stability Index (GSI)</b> measures overall sustainability and adaptation performance, formulated as: "
        "<i>GSI = 100 - Climate Risk Score + Sustainability Score</i> (Sustainability Score = Renewable Energy / 2)."
    )
    story.append(Paragraph(val_desc, body_style))
    story.append(Spacer(1, 8))
    eval_metrics = [
        [
            Paragraph("<b>Climate Assessment Index</b>", table_header_style),
            Paragraph("<b>Score / Value</b>", table_header_style),
            Paragraph("<b>Valuation Standing</b>", table_header_style),
        ],
        [
            Paragraph("Climate Risk Score", table_text_style),
            Paragraph(f"{risk_score} / 100", table_text_style),
            Paragraph(f"<b>{risk_cat}</b>", table_text_style),
        ],
        [
            Paragraph("Sustainability Performance Score", table_text_style),
            Paragraph(f"{data.get('sustainability_score', 0)} / 100", table_text_style),
            Paragraph("Based on Renewable Energy Adoption", table_text_style),
        ],
        [
            Paragraph("<b>Green Stability Index (GSI)</b>", table_text_style),
            Paragraph(f"<b>{gsi_score} / 100</b>", table_text_style),
            Paragraph(
                (
                    "High Resilience"
                    if gsi_score >= 70
                    else "Moderate Resilience" if gsi_score >= 40 else "Action Required"
                ),
                table_text_style,
            ),
        ],
    ]
    metrics_table = Table(eval_metrics, colWidths=[2.5 * inch, 1.5 * inch, 3.0 * inch])
    metrics_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), c_primary),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, c_border),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border),
                ("BACKGROUND", (0, -1), (-1, -1), c_light_bg),
            ]
        )
    )
    story.append(metrics_table)
    story.append(Spacer(1, 15))
    story.append(
        Paragraph("3. Climate Exposure Breakdown & Breakdown Metrics", h1_style)
    )
    story.append(
        Paragraph(
            "Specific risk drivers contributing to the corporate asset's exposure values are modeled below:",
            body_style,
        )
    )
    loc_contrib = 0
    ind_contrib = 0
    rev_contrib = 0
    ren_offset = 0
    loc = data.get("location", "")
    if loc == "Coastal":
        loc_contrib = 30
    elif loc == "Flood Prone":
        loc_contrib = 25
    elif loc == "Drought Prone":
        loc_contrib = 20
    elif loc == "Inland":
        loc_contrib = 5
    ind = data.get("industry", "")
    if ind == "Agriculture":
        ind_contrib = 20
    elif ind == "Manufacturing":
        ind_contrib = 15
    elif ind == "Logistics":
        ind_contrib = 10
    elif ind == "Retail":
        ind_contrib = 5
    elif ind == "IT Services":
        ind_contrib = 2
    rev = data.get("revenue", 0)
    if rev > 10000000:
        rev_contrib = 10
    ren = data.get("renewable_energy", 0)
    if ren > 50:
        ren_offset = -15
    factors_data = [
        [
            Paragraph("<b>Risk/Mitigation Vector</b>", table_header_style),
            Paragraph("<b>Score Effect</b>", table_header_style),
            Paragraph("<b>Vector Classification</b>", table_header_style),
        ],
        [
            Paragraph(f"Location Exposure ({loc})", table_text_style),
            Paragraph(f"+{loc_contrib}", table_text_style),
            Paragraph(
                (
                    "Critical Exposure"
                    if loc_contrib >= 30
                    else "Moderate Exposure" if loc_contrib > 5 else "Low Risk Context"
                ),
                table_text_style,
            ),
        ],
        [
            Paragraph(f"Sector Risk ({ind})", table_text_style),
            Paragraph(f"+{ind_contrib}", table_text_style),
            Paragraph(
                (
                    "High-impact Sector"
                    if ind_contrib >= 15
                    else (
                        "Medium-impact Sector"
                        if ind_contrib > 2
                        else "Low-impact Sector"
                    )
                ),
                table_text_style,
            ),
        ],
        [
            Paragraph("Annual Revenue Vulnerability", table_text_style),
            Paragraph(f"+{rev_contrib}", table_text_style),
            Paragraph(
                (
                    "Financial Exposure Modifier"
                    if rev_contrib > 0
                    else "Baseline Financial Risk"
                ),
                table_text_style,
            ),
        ],
        [
            Paragraph("Renewable Sourcing Offset", table_text_style),
            Paragraph(f"{ren_offset}", table_text_style),
            Paragraph(
                "Effective Mitigation" if ren_offset < 0 else "Sub-optimal Mitigation",
                table_text_style,
            ),
        ],
        [
            Paragraph("<b>Net Climate Risk Score</b>", table_text_style),
            Paragraph(f"<b>{risk_score}</b>", table_text_style),
            Paragraph(f"<b>{risk_cat} Standing</b>", table_text_style),
        ],
    ]
    factors_table = Table(factors_data, colWidths=[2.8 * inch, 1.2 * inch, 3.0 * inch])
    factors_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), c_primary),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, c_border),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, c_border),
                ("BACKGROUND", (0, -1), (-1, -1), c_light_bg),
            ]
        )
    )
    story.append(factors_table)
    story.append(Spacer(1, 15))
    story.append(PageBreak())
    story.append(
        Paragraph(
            "4. Actionable Climate Adaptation & Sustainability Recommendations",
            h1_style,
        )
    )
    story.append(
        Paragraph(
            "Based on the company profile, location hazards, and sector, the AI recommends the following mitigation covenants:",
            body_style,
        )
    )
    story.append(Spacer(1, 6))
    for rec in data.get("recommendations", []):
        para_content = f"<b>{rec}</b>"
        story.append(Paragraph(para_content, body_style))
        story.append(Spacer(1, 4))
    story.append(Spacer(1, 20))
    story.append(Spacer(1, 20))
    footer_text = (
        "<b>Disclaimer:</b> This document is generated dynamically by ClimateRisk Insight. Suggested calculations and index metrics "
        "are based on models utilizing corporate revenue, industry sector classifications, and environmental location profiles. "
        "Lenders, insurers, and underwriters must execute proprietary due diligence before committing to financial agreements."
    )
    story.append(
        Paragraph(
            footer_text,
            ParagraphStyle(
                "FText",
                parent=body_style,
                fontSize=7.5,
                leading=10,
                textColor=colors.HexColor("#94A3B8"),
            ),
        )
    )
    doc.build(story)
    buffer.seek(0)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
