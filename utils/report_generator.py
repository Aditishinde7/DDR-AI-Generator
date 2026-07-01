"""
utils/report_generator.py
--------------------------
Responsible for turning the final (user-reviewed) DDR content into a
professional, well-formatted Word (.docx) document — including inserting
the image the user picked for each area on the Review & Edit page.

Each item in ddr_data["area_wise_observations"] is expected to already
carry a resolved "image_path" key (full path on disk, or None) — that
resolution happens in app.py based on what the user selected/kept on the
review page, so this module stays purely about document layout.
"""

import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


def _add_heading(document, text, level=1):
    """Add a styled heading to the document."""
    heading = document.add_heading(text, level=level)
    for run in heading.runs:
        run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    return heading


def _add_body_text(document, text, italic=False):
    """Add a normal paragraph of body text."""
    paragraph = document.add_paragraph()
    run = paragraph.add_run(text if text else "Not Available")
    run.font.size = Pt(11)
    run.italic = italic
    return paragraph


def build_ddr_report(ddr_data: dict, output_path: str, generated_at: str = "") -> str:
    """
    Build the final DDR Word document.

    Args:
        ddr_data: Final, user-reviewed DDR dict. Each entry in
                  "area_wise_observations" may include a resolved
                  "image_path" (str or None).
        output_path: Full path where the .docx file should be saved.
        generated_at: Optional human-readable timestamp shown under the title.

    Returns:
        The output_path (for convenience / chaining).
    """
    document = Document()

    # --- Title ---------------------------------------------------------
    title = document.add_heading("Detailed Diagnostic Report", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_text = "Generated automatically by the DDR AI Report Generator"
    if generated_at:
        subtitle_text += f" — {generated_at}"
    document.add_paragraph(subtitle_text).alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_paragraph()  # spacing

    # --- 1. Property Issue Summary -------------------------------------
    _add_heading(document, "1. Property Issue Summary", level=1)
    _add_body_text(document, ddr_data.get("property_issue_summary"))

    # --- 2. Area-wise Observations (with images) ------------------------
    _add_heading(document, "2. Area-wise Observations", level=1)
    observations = ddr_data.get("area_wise_observations") or []

    if not observations:
        _add_body_text(document, "Not Available")
    else:
        for obs in observations:
            area_name = obs.get("area_name", "Unnamed Area")
            _add_heading(document, area_name, level=2)

            _add_body_text(document, f"Observation: {obs.get('observation', 'Not Available')}")
            _add_body_text(document, f"Thermal Finding: {obs.get('thermal_finding', 'Not Available')}")

            image_path = obs.get("image_path")
            if image_path and os.path.exists(image_path):
                try:
                    document.add_picture(image_path, width=Inches(4.0))
                except Exception:
                    _add_body_text(document, "Image Not Available", italic=True)
            else:
                _add_body_text(document, "Image Not Available", italic=True)

            document.add_paragraph()  # spacing between areas

    # --- 3. Probable Root Cause -----------------------------------------
    _add_heading(document, "3. Probable Root Cause", level=1)
    _add_body_text(document, ddr_data.get("probable_root_cause"))

    # --- 4. Severity Assessment ------------------------------------------
    _add_heading(document, "4. Severity Assessment", level=1)
    _add_body_text(document, ddr_data.get("severity_assessment"))

    # --- 5. Recommended Actions -------------------------------------------
    _add_heading(document, "5. Recommended Actions", level=1)
    actions = ddr_data.get("recommended_actions") or []
    if actions:
        for action in actions:
            document.add_paragraph(action, style="List Bullet")
    else:
        _add_body_text(document, "Not Available")

    # --- 6. Additional Notes ----------------------------------------------
    _add_heading(document, "6. Additional Notes", level=1)
    _add_body_text(document, ddr_data.get("additional_notes"))

    # --- 7. Missing or Unclear Information --------------------------------
    _add_heading(document, "7. Missing or Unclear Information", level=1)
    _add_body_text(document, ddr_data.get("missing_or_unclear_information"))

    # --- Save --------------------------------------------------------------
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    document.save(output_path)

    return output_path
