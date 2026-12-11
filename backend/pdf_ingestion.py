
import os
import json
import time
import hashlib

import pymupdf
import pytesseract
import cv2
import numpy as np

from langchain_community.document_loaders import PyPDFLoader

from backend.config import OCR_CACHE_DIR
from backend.timing import timed


# Tesseract configuration
TESSERACT_CMD = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

os.environ["TESSDATA_PREFIX"] = (
    r"C:\Program Files\Tesseract-OCR\tessdata"
)

pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


# Minimum meaningful characters required for normal text extraction.
MIN_TEXT_CHARS = 50

# Conservative thresholds for detecting suspicious extraction.
MIN_ALPHANUMERIC_RATIO = 0.45
MIN_VOWEL_RATIO = 0.10

# OCR quality settings
OCR_DPI = 300
OCR_PSM = 3

# Change this whenever OCR processing settings change.
OCR_CACHE_VERSION = "grayscale_psm3_300dpi_v2"


def is_text_quality_sufficient(text: str) -> bool:
    """
    Check whether extracted text is substantial enough
    to avoid unnecessary OCR.
    """

    if not text or not text.strip():
        return False

    alphanumeric_chars = [
        char for char in text if char.isalnum()
    ]

    if len(alphanumeric_chars) < MIN_TEXT_CHARS:
        return False

    total_chars = len(text.strip())

    alphanumeric_ratio = (
        len(alphanumeric_chars) / total_chars
    )

    if alphanumeric_ratio < MIN_ALPHANUMERIC_RATIO:
        return False

    alphabetic_chars = [
        char.lower()
        for char in text
        if char.isalpha()
    ]

    if alphabetic_chars:
        vowel_count = sum(
            char in "aeiou"
            for char in alphabetic_chars
        )

        vowel_ratio = (
            vowel_count / len(alphabetic_chars)
        )

        if vowel_ratio < MIN_VOWEL_RATIO:
            return False

    return True


def should_skip_ocr(text: str) -> bool:
    """
    Skip OCR when extracted text is readable,
    including short headings containing numbers.
    """

    if not text or not text.strip():
        return False

    cleaned_text = text.strip()

    # Short headings and titles can be valid content.
    if len(cleaned_text) >= 15:
        words = cleaned_text.split()

        # Allow numeric tokens such as "3" in headings.
        valid_tokens = all(
            any(char.isalnum() for char in word)
            and all(
                char.isalnum() or char in "-'.,:;()"
                for char in word
            )
            for word in words
        )

        alphabetic_words = sum(
            any(char.isalpha() for char in word)
            for word in words
        )

        if valid_tokens and alphabetic_words >= 2:
            return True

    return is_text_quality_sufficient(cleaned_text)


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
        json.dump(
            cache,
            file,
            ensure_ascii=False,
            indent=2
        )


def perform_ocr(page):
    """
    Render a PDF page, convert it to grayscale,
    and extract text using Tesseract PSM 3.
    """

    pix = page.get_pixmap(
        dpi=OCR_DPI,
        alpha=False
    )

    image = np.frombuffer(
        pix.samples,
        dtype=np.uint8
    ).reshape(
        pix.height,
        pix.width,
        pix.n
    )

    gray_image = cv2.cvtColor(
        image,
        cv2.COLOR_RGB2GRAY
    )

    text = pytesseract.image_to_string(
        gray_image,
        lang="eng",
        config=f"--psm {OCR_PSM}"
    )

    return text.strip()


def load_pdf(file_path: str):

    # First extract text using the normal PDF loader.
    with timed("ingest", "pdf_text_extraction") as info:
        loader = PyPDFLoader(file_path)
        documents = loader.load()
        info["pages"] = len(documents)

    # Generate a cache key based on PDF contents.
    with timed("ingest", "pdf_hash_and_cache_load"):
        pdf_hash = get_pdf_hash(file_path)

        cache_file = os.path.join(
            OCR_CACHE_DIR,
            f"{pdf_hash}.json"
        )

        ocr_cache = load_ocr_cache(cache_file)

    pdf = pymupdf.open(file_path)

    ocr_cache_hits = 0
    ocr_cache_misses = 0
    ocr_engine_seconds = 0.0
    ocr_cache_write_seconds = 0.0
    ocr_skipped_pages = 0

    try:

        for page_number, document in enumerate(documents):

            text = (
                document.page_content or ""
            ).strip()

            # Skip OCR when extracted text is readable.
            if should_skip_ocr(text):
                document.metadata["ocr_used"] = False
                ocr_skipped_pages += 1
                continue

            # Versioned cache key prevents reuse of old OCR results.
            cache_key = (
                f"{OCR_CACHE_VERSION}:{page_number}"
            )

            if cache_key in ocr_cache:

                print(
                    f"OCR cache hit: page {page_number + 1}"
                )

                ocr_cache_hits += 1
                ocr_text = ocr_cache[cache_key]

            else:

                print(
                    f"OCR cache miss: page {page_number + 1}"
                )

                ocr_cache_misses += 1

                ocr_start = time.perf_counter()

                page = pdf.load_page(page_number)

                ocr_text = perform_ocr(page)

                ocr_engine_seconds += (
                    time.perf_counter() - ocr_start
                )

                # Cache the OCR result.
                write_start = time.perf_counter()

                ocr_cache[cache_key] = ocr_text

                save_ocr_cache(
                    cache_file,
                    ocr_cache
                )

                ocr_cache_write_seconds += (
                    time.perf_counter() - write_start
                )

            document.page_content = ocr_text
            document.metadata["ocr_used"] = True

    finally:
        pdf.close()

    pages_needing_ocr = (
        ocr_cache_hits + ocr_cache_misses
    )

    print(
        f"[PROFILE][ingest] ocr: "
        f"engine={ocr_engine_seconds:.2f}s "
        f"cache_write={ocr_cache_write_seconds:.2f}s "
        f"pages_total={len(documents)} "
        f"pages_needing_ocr={pages_needing_ocr} "
        f"cache_hits={ocr_cache_hits} "
        f"cache_misses={ocr_cache_misses} "
        f"skipped_pages={ocr_skipped_pages}"
    )

    return documents
