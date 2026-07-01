"""
app.py
------
Main Flask application for the DDR AI Report Generator.

Workflow:
1. User uploads two PDFs (Inspection Report + Thermal Report).
2. We extract text from both using utils/pdf_reader.py.
3. We extract images from both using utils/image_extractor.py.
4. We merge the text and send it to Groq via utils/ai_processor.py.
5. We show the user a Review & Edit page: they can edit any AI-generated
   text, add/remove observation areas, and pick/remove/reorder images
   from a gallery of everything extracted from the two PDFs.
6. Once confirmed, we build a Word (.docx) AND a PDF report (with
   images) using utils/report_generator.py and utils/pdf_report_generator.py.
7. The finalized report is saved to a small local history database so the
   user can come back and re-download it later.
"""

import os
import traceback
import uuid
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, send_from_directory, abort
)
from werkzeug.utils import secure_filename

import config
from utils.pdf_reader import extract_text_from_pdf
from utils.image_extractor import extract_images_from_pdf
from utils.ai_processor import generate_ddr_content
from utils.image_matcher import suggest_images_for_areas
from utils.report_generator import build_ddr_report
from utils.pdf_report_generator import build_ddr_report_pdf
from utils import session_store, history_db

app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH

history_db.init_db()


def allowed_file(filename: str) -> bool:
    """Check that the uploaded file has a .pdf extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in config.ALLOWED_EXTENSIONS


# ---------------------------------------------------------------------------
# Step 1: Upload page
# ---------------------------------------------------------------------------
@app.route("/", methods=["GET"])
def index():
    """Render the upload page."""
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Step 2: Upload -> extract -> AI generate -> go to Review & Edit page
# ---------------------------------------------------------------------------
@app.route("/generate", methods=["POST"])
def generate_report():
    """
    Handle the upload + text/image extraction + AI generation.
    Any failure at any step shows a friendly error back on the home page
    instead of crashing the app. On success, the user is taken to a
    Review & Edit page (not directly to the final download).
    """
    try:
        inspection_file = request.files.get("inspection_report")
        thermal_file = request.files.get("thermal_report")

        if not inspection_file or inspection_file.filename == "":
            flash("Please upload an Inspection Report PDF.", "error")
            return redirect(url_for("index"))

        if not thermal_file or thermal_file.filename == "":
            flash("Please upload a Thermal Report PDF.", "error")
            return redirect(url_for("index"))

        if not allowed_file(inspection_file.filename) or not allowed_file(thermal_file.filename):
            flash("Only PDF files are allowed for both reports.", "error")
            return redirect(url_for("index"))

        # Use a unique job ID so multiple users / runs don't overwrite
        # each other's files.
        job_id = uuid.uuid4().hex[:8]

        inspection_filename = secure_filename(f"{job_id}_inspection.pdf")
        thermal_filename = secure_filename(f"{job_id}_thermal.pdf")

        inspection_path = os.path.join(config.UPLOAD_FOLDER, inspection_filename)
        thermal_path = os.path.join(config.UPLOAD_FOLDER, thermal_filename)

        inspection_file.save(inspection_path)
        thermal_file.save(thermal_path)

        # -----------------------------------------------------------
        # Extract text from both PDFs
        # -----------------------------------------------------------
        inspection_text = extract_text_from_pdf(inspection_path)
        thermal_text = extract_text_from_pdf(thermal_path)

        # -----------------------------------------------------------
        # Extract images from both PDFs into extracted_images/<job_id>/
        # -----------------------------------------------------------
        job_image_folder = os.path.join(config.EXTRACTED_IMAGES_FOLDER, job_id)
        inspection_images = extract_images_from_pdf(inspection_path, job_image_folder, "inspection")
        thermal_images = extract_images_from_pdf(thermal_path, job_image_folder, "thermal")
        all_images = inspection_images + thermal_images

        # -----------------------------------------------------------
        # Send merged text to Groq and get structured DDR
        # -----------------------------------------------------------
        ddr_data = generate_ddr_content(inspection_text, thermal_text)

        # -----------------------------------------------------------
        # Pre-suggest an image for each area (user can change this later)
        # -----------------------------------------------------------
        suggestions = suggest_images_for_areas(ddr_data.get("area_wise_observations") or [], all_images)

        # -----------------------------------------------------------
        # Persist everything needed for the Review & Edit page
        # -----------------------------------------------------------
        session_store.save_job(job_id, {
            "ddr_data": ddr_data,
            "images": all_images,
            "suggestions": suggestions,
            "inspection_filename": inspection_filename,
            "thermal_filename": thermal_filename,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })

        return redirect(url_for("review", job_id=job_id))

    except ValueError as known_error:
        flash(f"Something went wrong: {known_error}", "error")
        return redirect(url_for("index"))

    except Exception:
        traceback.print_exc()
        flash("An unexpected error occurred while processing your documents. Please try again.", "error")
        return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Step 3: Review & Edit page
# ---------------------------------------------------------------------------
@app.route("/review/<job_id>", methods=["GET"])
def review(job_id):
    """Show the editable AI-generated content + image gallery for this job."""
    job = session_store.load_job(job_id)
    if not job:
        flash("We couldn't find that report session. Please generate it again.", "error")
        return redirect(url_for("index"))

    return render_template(
        "review.html",
        job_id=job_id,
        ddr_data=job["ddr_data"],
        images=job["images"],
        suggestions=job.get("suggestions", {}),
    )


# ---------------------------------------------------------------------------
# Step 4: Finalize -> build .docx + .pdf from the edited content
# ---------------------------------------------------------------------------
@app.route("/finalize/<job_id>", methods=["POST"])
def finalize(job_id):
    """Take the edited form data, build the final docx + pdf, and save history."""
    job = session_store.load_job(job_id)
    if not job:
        flash("We couldn't find that report session. Please generate it again.", "error")
        return redirect(url_for("index"))

    try:
        form = request.form

        # -----------------------------------------------------------
        # Which images did the user keep in the gallery?
        # (Anything unchecked is treated as removed / excluded.)
        # -----------------------------------------------------------
        included_filenames = set(form.getlist("gallery_include[]"))
        image_lookup = {img["filename"]: img for img in job["images"]}

        # -----------------------------------------------------------
        # Rebuild top-level text fields
        # -----------------------------------------------------------
        final_ddr = {
            "property_issue_summary": form.get("property_issue_summary", "").strip() or "Not Available",
            "probable_root_cause": form.get("probable_root_cause", "").strip() or "Not Available",
            "severity_assessment": form.get("severity_assessment", "").strip() or "Not Available",
            "additional_notes": form.get("additional_notes", "").strip() or "Not Available",
            "missing_or_unclear_information": form.get("missing_or_unclear_information", "").strip() or "Not Available",
        }

        # -----------------------------------------------------------
        # Recommended actions (repeatable text inputs)
        # -----------------------------------------------------------
        actions = [a.strip() for a in form.getlist("recommended_actions[]") if a.strip()]
        final_ddr["recommended_actions"] = actions

        # -----------------------------------------------------------
        # Area-wise observations (repeatable blocks, parallel arrays)
        # -----------------------------------------------------------
        area_names = form.getlist("area_name[]")
        area_observations = form.getlist("area_observation[]")
        area_thermals = form.getlist("area_thermal[]")
        area_images = form.getlist("area_image[]")  # filename or "" / "none"

        observations = []
        used_images_count = 0
        for i in range(len(area_names)):
            name = area_names[i].strip() if i < len(area_names) else ""
            if not name:
                continue  # a blank area block was left empty; skip it

            selected_filename = area_images[i] if i < len(area_images) else ""
            image_path = None
            if selected_filename and selected_filename != "none" and selected_filename in included_filenames:
                matched = image_lookup.get(selected_filename)
                if matched:
                    image_path = matched["path"]
                    used_images_count += 1

            observations.append({
                "area_name": name,
                "observation": (area_observations[i].strip() if i < len(area_observations) and area_observations[i].strip() else "Not Available"),
                "thermal_finding": (area_thermals[i].strip() if i < len(area_thermals) and area_thermals[i].strip() else "Not Available"),
                "image_path": image_path,
                "image_filename": selected_filename if image_path else None,
            })

        final_ddr["area_wise_observations"] = observations

        # -----------------------------------------------------------
        # Build the final Word + PDF reports
        # -----------------------------------------------------------
        generated_at = datetime.now().strftime("%d %b %Y, %I:%M %p")
        docx_filename = f"DDR_Report_{job_id}.docx"
        pdf_filename = f"DDR_Report_{job_id}.pdf"
        docx_path = os.path.join(config.OUTPUT_FOLDER, docx_filename)
        pdf_path = os.path.join(config.OUTPUT_FOLDER, pdf_filename)

        build_ddr_report(final_ddr, docx_path, generated_at=generated_at)
        build_ddr_report_pdf(final_ddr, pdf_path, generated_at=generated_at)

        # -----------------------------------------------------------
        # Save to report history
        # -----------------------------------------------------------
        history_db.add_report(
            job_id=job_id,
            summary=final_ddr.get("property_issue_summary", ""),
            docx_filename=docx_filename,
            pdf_filename=pdf_filename,
            image_count=used_images_count,
        )

        # Session data no longer needed once finalized.
        session_store.delete_job(job_id)

        return redirect(url_for("result", job_id=job_id))

    except Exception:
        traceback.print_exc()
        flash("An unexpected error occurred while building your report. Please try again.", "error")
        return redirect(url_for("review", job_id=job_id))


# ---------------------------------------------------------------------------
# Step 5: Result page (download links)
# ---------------------------------------------------------------------------
@app.route("/result/<job_id>", methods=["GET"])
def result(job_id):
    report = history_db.get_report_by_job_id(job_id)
    if not report:
        flash("We couldn't find that finished report.", "error")
        return redirect(url_for("index"))

    return render_template("result.html", report=report)


# ---------------------------------------------------------------------------
# Report history page
# ---------------------------------------------------------------------------
@app.route("/history", methods=["GET"])
def history():
    reports = history_db.get_all_reports()
    return render_template("history.html", reports=reports)


# ---------------------------------------------------------------------------
# File-serving routes
# ---------------------------------------------------------------------------
@app.route("/download/<filename>")
def download_report(filename):
    """Serve a generated .docx or .pdf report for download."""
    safe_name = secure_filename(filename)
    return send_from_directory(config.OUTPUT_FOLDER, safe_name, as_attachment=True)


@app.route("/image/<job_id>/<filename>")
def serve_extracted_image(job_id, filename):
    """Serve an extracted image thumbnail for the Review & Edit gallery."""
    safe_job_id = "".join(ch for ch in job_id if ch.isalnum())
    safe_name = secure_filename(filename)
    folder = os.path.join(config.EXTRACTED_IMAGES_FOLDER, safe_job_id)
    if not os.path.exists(os.path.join(folder, safe_name)):
        abort(404)
    return send_from_directory(folder, safe_name)


if __name__ == "__main__":
    app.run(debug=config.DEBUG, host="0.0.0.0", port=5000)
