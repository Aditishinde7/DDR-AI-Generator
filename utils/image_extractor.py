"""
utils/image_extractor.py
-------------------------
Responsible for extracting embedded images from a PDF and saving them to
the extracted_images/ folder, so they can later be reviewed, filtered, and
inserted into the final DDR report.
"""

import os
import fitz  # PyMuPDF
from PIL import Image
import io


def extract_images_from_pdf(pdf_path: str, output_folder: str, prefix: str) -> list:
    """
    Extract every embedded image from a PDF and save it as a PNG file.

    Args:
        pdf_path: Full path to the source PDF.
        output_folder: Folder where extracted images will be saved.
        prefix: A short label (e.g. "inspection" or "thermal") used to
                build unique, readable filenames, to avoid filename clashes
                between the two reports, and to tag each image's source.

    Returns:
        A list of dictionaries, one per extracted image, each containing:
            {
                "filename": "inspection_p1_img1.png",
                "path": "/full/path/to/extracted_images/inspection_p1_img1.png",
                "page": 1,
                "source": "inspection"
            }
        Returns an empty list if the PDF has no images or extraction fails
        for a particular image (a single bad image will not stop the rest).
    """
    os.makedirs(output_folder, exist_ok=True)
    extracted_images = []

    try:
        with fitz.open(pdf_path) as doc:
            for page_index in range(len(doc)):
                page = doc[page_index]
                image_list = page.get_images(full=True)

                for img_index, img in enumerate(image_list, start=1):
                    xref = img[0]
                    try:
                        base_image = doc.extract_image(xref)
                        image_bytes = base_image["image"]

                        # Use Pillow to normalize the image to PNG format.
                        # This keeps things consistent for python-docx and
                        # reportlab later, since both handle PNG reliably.
                        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

                        # Skip tiny decorative images (logos, bullets, etc.)
                        # that are almost never a real inspection photo.
                        if pil_image.width < 80 or pil_image.height < 80:
                            continue

                        filename = f"{prefix}_p{page_index + 1}_img{img_index}.png"
                        full_path = os.path.join(output_folder, filename)
                        pil_image.save(full_path, "PNG")

                        extracted_images.append({
                            "filename": filename,
                            "path": full_path,
                            "page": page_index + 1,
                            "source": prefix,
                        })
                    except Exception:
                        # Skip any single image that fails to decode/save,
                        # but keep processing the rest of the document.
                        continue

        return extracted_images

    except Exception as exc:
        raise ValueError(f"Failed to extract images from PDF '{pdf_path}': {exc}")
