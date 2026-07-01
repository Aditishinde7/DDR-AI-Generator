"""
utils/pdf_report_generator.py
------------------------------
Builds a PDF version of the final (user-reviewed) DDR report, using
reportlab. This is a from-scratch PDF build (not a Word-to-PDF
conversion), so it works the same way on Windows/Mac/Linux with no extra
software (like LibreOffice or MS Word) installed.
"""

import os

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, ListFlowable, ListItem,
)

NAVY = colors.HexColor("#1F4E79")

styles = getSampleStyleSheet()
STYLE_TITLE = ParagraphStyle(
    "DDRTitle", parent=styles["Title"], textColor=NAVY, fontSize=22, spaceAfter=4,
)
STYLE_SUBTITLE = ParagraphStyle(
    "DDRSubtitle", parent=styles["Normal"], alignment=1, textColor=colors.HexColor("#5A6B7B"),
    spaceAfter=18,
)
STYLE_H1 = ParagraphStyle(
    "DDRHeading1", parent=styles["Heading1"], textColor=NAVY, spaceBefore=14, spaceAfter=8,
)
STYLE_H2 = ParagraphStyle(
    "DDRHeading2", parent=styles["Heading2"], textColor=colors.HexColor("#2C3E50"),
    spaceBefore=10, spaceAfter=6,
)
STYLE_BODY = ParagraphStyle(
    "DDRBody", parent=styles["Normal"], fontSize=11, leading=15, spaceAfter=6,
)
STYLE_ITALIC = ParagraphStyle(
    "DDRItalic", parent=STYLE_BODY, fontName="Helvetica-Oblique", textColor=colors.HexColor("#7A7A7A"),
)


def _safe(text) -> str:
    """Escape text for reportlab's mini-HTML paragraph markup."""
    text = text if text else "Not Available"
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _fit_image(image_path: str, max_width_in: float = 4.0):
    """Return a reportlab Image flowable scaled to max_width_in, keeping aspect ratio."""
    with PILImage.open(image_path) as im:
        w, h = im.size
    max_width = max_width_in * inch
    scale = max_width / float(w)
    return Image(image_path, width=max_width, height=h * scale)


def build_ddr_report_pdf(ddr_data: dict, output_path: str, generated_at: str = "") -> str:
    """
    Build the final DDR PDF document.

    Args:
        ddr_data: Final, user-reviewed DDR dict (same shape used by
                  report_generator.build_ddr_report), where each area may
                  include a resolved "image_path" (str or None).
        output_path: Full path where the .pdf file should be saved.
        generated_at: Optional human-readable timestamp shown under the title.

    Returns:
        The output_path (for convenience / chaining).
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        topMargin=0.7 * inch, bottomMargin=0.7 * inch,
        leftMargin=0.75 * inch, rightMargin=0.75 * inch,
    )
    story = []

    # --- Title -----------------------------------------------------------
    story.append(Paragraph("Detailed Diagnostic Report", STYLE_TITLE))
    subtitle = "Generated automatically by the DDR AI Report Generator"
    if generated_at:
        subtitle += f" — {generated_at}"
    story.append(Paragraph(subtitle, STYLE_SUBTITLE))

    # --- 1. Property Issue Summary ----------------------------------------
    story.append(Paragraph("1. Property Issue Summary", STYLE_H1))
    story.append(Paragraph(_safe(ddr_data.get("property_issue_summary")), STYLE_BODY))

    # --- 2. Area-wise Observations ------------------------------------------
    story.append(Paragraph("2. Area-wise Observations", STYLE_H1))
    observations = ddr_data.get("area_wise_observations") or []

    if not observations:
        story.append(Paragraph("Not Available", STYLE_BODY))
    else:
        for obs in observations:
            story.append(Paragraph(_safe(obs.get("area_name", "Unnamed Area")), STYLE_H2))
            story.append(Paragraph(f"<b>Observation:</b> {_safe(obs.get('observation'))}", STYLE_BODY))
            story.append(Paragraph(f"<b>Thermal Finding:</b> {_safe(obs.get('thermal_finding'))}", STYLE_BODY))

            image_path = obs.get("image_path")
            if image_path and os.path.exists(image_path):
                try:
                    story.append(_fit_image(image_path))
                    story.append(Spacer(1, 10))
                except Exception:
                    story.append(Paragraph("Image Not Available", STYLE_ITALIC))
            else:
                story.append(Paragraph("Image Not Available", STYLE_ITALIC))

            story.append(Spacer(1, 6))

    # --- 3. Probable Root Cause ------------------------------------------
    story.append(Paragraph("3. Probable Root Cause", STYLE_H1))
    story.append(Paragraph(_safe(ddr_data.get("probable_root_cause")), STYLE_BODY))

    # --- 4. Severity Assessment -------------------------------------------
    story.append(Paragraph("4. Severity Assessment", STYLE_H1))
    story.append(Paragraph(_safe(ddr_data.get("severity_assessment")), STYLE_BODY))

    # --- 5. Recommended Actions --------------------------------------------
    story.append(Paragraph("5. Recommended Actions", STYLE_H1))
    actions = ddr_data.get("recommended_actions") or []
    if actions:
        items = [ListItem(Paragraph(_safe(a), STYLE_BODY)) for a in actions]
        story.append(ListFlowable(items, bulletType="bullet", start="circle"))
    else:
        story.append(Paragraph("Not Available", STYLE_BODY))

    # --- 6. Additional Notes -------------------------------------------------
    story.append(Paragraph("6. Additional Notes", STYLE_H1))
    story.append(Paragraph(_safe(ddr_data.get("additional_notes")), STYLE_BODY))

    # --- 7. Missing or Unclear Information ------------------------------------
    story.append(Paragraph("7. Missing or Unclear Information", STYLE_H1))
    story.append(Paragraph(_safe(ddr_data.get("missing_or_unclear_information")), STYLE_BODY))

    doc.build(story)
    return output_path
