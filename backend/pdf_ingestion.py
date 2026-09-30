import os
import json
import hashlib

import pymupdf
from langchain_community.document_loaders import PyPDFLoader

from backend.config import OCR_CACHE_DIR

os.environ["TESSDATA_PREFIX"] = r"C:\Program Files\Tesseract-OCR\tessdata"

# A page with fewer than this many meaningful characters is treated
# as potentially scanned/image-only and sent through OCR.
MIN_TEXT_CHARS = 50

# Higher DPI gives OCR better image quality but takes more time.
OCR_DPI = 150


def get_pdf_hash(file_path: str):
    with open(file_path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()


def load_ocr_cache(cache_file):
    if not os.path.exists(cache_file):
        return {}

    with open(cache_file, "r", encoding="utf-8") as file:
        return json.load(file)


def save_ocr_cache(cache_file, cache):
    os.makedirs(OCR_CACHE_DIR, exist_ok=True)

    with open(cache_file, "w", encoding="utf-8") as file:
        json.dump(cache, file, ensure_ascii=False, indent=2)


def load_pdf(file_path: str):
    # First try the normal, fast PDF text extraction.
    loader = PyPDFLoader(file_path)
    documents = loader.load()

    # Create a unique cache file based on the PDF's contents.
    pdf_hash = get_pdf_hash(file_path)
    cache_file = os.path.join(OCR_CACHE_DIR, f"{pdf_hash}.json")
    ocr_cache = load_ocr_cache(cache_file)

    pdf = pymupdf.open(file_path)

    try:
        for page_number, document in enumerate(documents):
            text = (document.page_content or "").strip()

            # Count actual alphanumeric characters rather than whitespace.
            meaningful_chars = sum(
                character.isalnum()
                for character in text
            )

            # Normal PDF text exists → keep it.
            if meaningful_chars >= MIN_TEXT_CHARS:
                document.metadata["ocr_used"] = False
                continue

            # Little/no text → check OCR cache first.
            cache_key = str(page_number)

            if cache_key in ocr_cache:
                print(f"OCR cache hit: page {page_number + 1}")
                ocr_text = ocr_cache[cache_key]

            else:
                print(f"OCR cache miss: page {page_number + 1}")

                page = pdf.load_page(page_number)

                text_page = page.get_textpage_ocr(
                    language="eng",
                    dpi=OCR_DPI,
                    full=True,
                )

                ocr_text = page.get_text(
                    "text",
                    textpage=text_page
                ).strip()

                # Save OCR result in cache.
                ocr_cache[cache_key] = ocr_text
                save_ocr_cache(cache_file, ocr_cache)

            document.page_content = ocr_text
            document.metadata["ocr_used"] = True

    finally:
        pdf.close()

    return documents