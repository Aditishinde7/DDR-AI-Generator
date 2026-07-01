# DDR AI Report Generator

A Flask web application that converts raw site **Inspection Report** and **Thermal Report** PDFs into a single, structured, client-ready **Detailed Diagnostic Report (DDR)** — complete with extracted images — using the **Groq AI API**.

You review and edit everything the AI writes before anything is finalized, manage which extracted images go where, and download the finished report as **both Word (.docx) and PDF**. Every report you generate is also saved to a local **Report History** page for later re-download.

---

## ✨ What's new in this version

| Feature | Description |
|---|---|
| **Groq API** | Switched from Gemini to Groq (`llama-3.3-70b-versatile` by default) — fast, free-tier friendly. |
| **Review & Edit step** | Before the final report is built, you get an editable draft: change any text, add/remove observation areas, edit recommended actions. |
| **Image Gallery** | See every image extracted from both PDFs. Uncheck any you don't want, and reorder them with ▲ / ▼. |
| **Per-area image picker** | For each area-wise observation, pick exactly which image should appear there from a dropdown. |
| **PDF export** | The app now builds **both** a `.docx` and a `.pdf` version of the final report (built natively, no MS Word / LibreOffice required). |
| **Report History** | Every finalized report is logged to a small local database (`history.db`) with a `/history` page to re-download old reports anytime. |

---

## What it does (step by step)

1. You upload two PDFs: an Inspection Report and a Thermal Report.
2. The app extracts all text and all embedded images from both PDFs.
3. The merged text is sent to **Groq** with a structured prompt.
4. Groq returns a structured JSON DDR with 7 required sections.
5. You land on a **Review & Edit** page — tweak any text, add/remove areas, and assign images from the gallery.
6. When you click **Build Final Report**, the app generates a Word (`.docx`) **and** a PDF (`.pdf`) report, with your chosen images placed under the matching area.
7. You get download links for both files, and the report is saved to your **Report History**.

This is designed to **generalise** — upload any similar pair of inspection/thermal PDFs and it will still produce a structured DDR, never inventing facts, explicitly writing "Not Available" for missing information, and noting conflicts between the two reports.

---

## Tech Stack

| Purpose | Tool |
|---|---|
| Web framework | Flask |
| PDF text & image extraction | PyMuPDF (`fitz`) |
| Image processing | Pillow |
| Word report generation | python-docx |
| PDF report generation | reportlab |
| AI report generation | **Groq API** (`groq` Python SDK) |
| Report history | SQLite (built into Python, no setup needed) |
| Frontend | HTML, CSS, vanilla JavaScript |

---

## Project Structure

```
DDR-AI-Generator/
├── app.py                       # Main Flask app & routes
├── config.py                    # Paths, env vars, app settings  <-- Groq settings live here
├── requirements.txt             # Python dependencies
├── .env.example                 # Template for your Groq API key
├── README.md
├── templates/
│   ├── index.html               # Upload page
│   ├── review.html              # NEW: Review & Edit page (text + image gallery)
│   ├── result.html              # Download page (Word + PDF)
│   └── history.html             # NEW: Report history page
├── static/
│   └── style.css                # All styling
├── uploads/                     # Uploaded PDFs land here temporarily
├── output/                      # Generated .docx / .pdf reports
├── extracted_images/            # Images extracted from the PDFs
├── sessions/                    # NEW: temporary AI draft data (auto-cleaned per job)
├── history.db                   # NEW: created automatically on first run
└── utils/
    ├── pdf_reader.py             # Extracts text from a PDF
    ├── image_extractor.py        # Extracts images from a PDF
    ├── image_matcher.py          # NEW: suggests a default image per area
    ├── ai_processor.py           # Builds the prompt & calls Groq
    ├── report_generator.py       # Builds the final .docx report
    ├── pdf_report_generator.py   # NEW: builds the final .pdf report
    ├── session_store.py          # NEW: saves the AI draft between steps
    └── history_db.py             # NEW: SQLite report history
```

---

## 1. Installation

### Step 1 — Open a terminal in the project folder

```bash
cd DDR-AI-Generator
```

### Step 2 — Create a virtual environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Mac / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

This installs: Flask, PyMuPDF, python-docx, Pillow, groq, reportlab, python-dotenv.

---

## 2. Add your Groq API Key — 📍 THIS IS THE ONLY PLACE YOU NEED TO EDIT

### Step 1 — Get a free Groq API key

1. Go to **https://console.groq.com** and sign up (free).
2. Go to **https://console.groq.com/keys**.
3. Click **"Create API Key"**, name it anything, and copy the key it shows you (you only see it once).

### Step 2 — Create your `.env` file

Copy the example file:

**Windows:**
```bash
copy .env.example .env
```

**Mac/Linux:**
```bash
cp .env.example .env
```

### Step 3 — Paste your key into `.env`

Open the new `.env` file in any text editor. It looks like this:

```
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
SECRET_KEY=ddr-ai-report-generator-secret-key
FLASK_DEBUG=True
```

Replace `your_groq_api_key_here` with the key you copied from the Groq console. That's it — **you never need to touch `app.py`, `config.py`, or any other code file** to run this project. The `.env` file is the only place your key goes.

> If you ever want to use a different Groq model (e.g. a faster/cheaper one like `llama-3.1-8b-instant`), just change the `GROQ_MODEL` line in `.env` — no code changes needed. Full list of models: https://console.groq.com/docs/models

---

## 3. Running the project

```bash
python app.py
```

Then open your browser at: **http://127.0.0.1:5000**

You should see the "DDR AI Report Generator" upload page.

---

## 4. How to use it (one by one)

1. **Upload** — Choose your Inspection Report PDF and your Thermal Report PDF, then click **Generate Report**.
2. **Wait** — This takes ~10–30 seconds (Groq is fast) while the app extracts text/images and calls the AI.
3. **Review & Edit** — You'll land on an editable draft:
   - Edit any of the 7 sections' text directly in the text boxes.
   - Under **Area-wise Observations**, edit each area's name/observation/thermal finding, or click **+ Add Area** / **✕ Remove Area**.
   - For each area, use the **Image for this area** dropdown to pick exactly which extracted image should appear there (or "No Image").
   - Scroll down to the **Image Gallery** to see every image extracted from both PDFs. Uncheck any you don't want in the report, and use ▲ / ▼ to reorder them.
4. **Build Final Report** — Click the button at the bottom. This builds both the `.docx` and `.pdf` versions.
5. **Download** — You'll see download buttons for both the Word and PDF report.
6. **Report History** — Click "📜 Report History" anytime (from the upload page or the top nav) to see and re-download every report you've ever generated.

---

## 5. How the AI workflow works (step by step)

1. **Upload** — Flask receives both PDFs and saves them under `uploads/` with a unique job ID.
2. **Text extraction** (`utils/pdf_reader.py`) — PyMuPDF reads every page of both PDFs and returns plain text, page by page.
3. **Image extraction** (`utils/image_extractor.py`) — PyMuPDF pulls every embedded image out of both PDFs (skipping tiny decorative ones), Pillow normalises each one to PNG, and they're saved under `extracted_images/<job_id>/`.
4. **Prompt building & AI call** (`utils/ai_processor.py`) — The extracted text from both reports is inserted into a strict prompt sent to **Groq**, which:
   - Forces the AI to return **JSON only**, in a fixed schema matching the 7 required DDR sections.
   - Instructs it to never invent facts, to write "Not Available" for missing info, and to flag conflicts between the two reports.
   - The JSON response is parsed (with fallback cleanup for stray markdown fences).
5. **Draft suggestion** (`utils/image_matcher.py`) — A best-effort guess is made for which extracted image goes with which area, purely to pre-fill the Review page — nothing is final yet.
6. **Review & Edit** (`templates/review.html`) — You confirm or change every piece of text and every image assignment.
7. **Report generation** (`utils/report_generator.py` + `utils/pdf_report_generator.py`) — Once you click "Build Final Report", both a Word and a PDF document are generated from your final, edited data — each of the 7 sections as a styled heading + content, with your chosen image inserted under each area (or "Image Not Available" if you left it blank).
8. **History logging** (`utils/history_db.py`) — The finalized report's summary and filenames are saved to `history.db` (SQLite) so you can find it again later on the `/history` page.

---

## 6. Error handling

- Missing or non-PDF uploads → friendly flash message, no crash.
- PDF that can't be read → caught and reported clearly.
- Missing Groq API key → clear error message telling you to add it to `.env`.
- Groq API failure or malformed response → caught and reported; app stays usable.
- Any other unexpected error → logged to the console, generic friendly message shown to the user.

---

## 7. Notes & Limitations

- The default image-to-area suggestion on the Review page is a **best-effort heuristic** (filename hints + positional fallback) — you always get the final say via the dropdowns and gallery.
- Very large PDFs are truncated to ~30,000 characters per document before being sent to the AI, to keep prompts within model limits.
- The quality of the DDR depends entirely on how much detail exists in the source PDFs — if the source text is sparse, sections will correctly say "Not Available" rather than guessing.
- The PDF report is generated natively (via `reportlab`), not converted from the Word file, so no extra software (MS Word, LibreOffice) is required on your machine.
- Report History and session drafts are stored locally (SQLite file + JSON files) — nothing is sent anywhere except the text you send to Groq for AI processing.
