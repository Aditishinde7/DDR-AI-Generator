"""
utils/pdf_reader.py
--------------------
Responsible for extracting plain text from a PDF file.

We use PyMuPDF (imported as `fitz`) because it is fast, has no external
system dependencies, and gives reliable text extraction page by page.
"""

import fitz  # PyMuPDF


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract all text from a PDF file, page by page.

    Args:
        pdf_path: Full path to the PDF file on disk.

    Returns:
        A single string containing the text of every page, with a page
        marker inserted between pages so the AI model can understand the
        document structure (which page an observation came from).

    Raises:
        ValueError: if the file cannot be opened or read.
    """
    try:
        text_chunks = []
        with fitz.open(pdf_path) as doc:
            for page_number, page in enumerate(doc, start=1):
                page_text = page.get_text("text").strip()
                if page_text:
                    text_chunks.append(f"\n--- Page {page_number} ---\n{page_text}")
                else:
                    # Some pages (e.g. pure image/thermal pages) may have no
                    # extractable text. We note this so context isn't lost.
                    text_chunks.append(f"\n--- Page {page_number} ---\n[No extractable text on this page]")

        full_text = "\n".join(text_chunks).strip()

        if not full_text:
            return "[No text could be extracted from this document]"

        return full_text

    except Exception as exc:
        # Re-raise as a clear, app-level error so app.py can show a
        # friendly message to the user instead of crashing.
        raise ValueError(f"Failed to read PDF '{pdf_path}': {exc}")
