"""
Robust PDF text extractor — three mandatory layers, cascade fallback.

Layer 1 — pdfplumber : text-based PDFs + table extraction.
Layer 2 — PyMuPDF    : alternative text-layer parser (complex layouts, odd fonts).
Layer 3 — Tesseract  : OCR for scanned / image-only PDFs.

All three libraries are required (no graceful degradation).
The cascade stops at the first layer whose output meets the quality threshold
(MIN_CHARS_PER_PAGE).  Tables are always taken from pdfplumber when available.

Public API
──────────
    result = extract_pdf(pdf_bytes: bytes) -> dict
        result["text"]   — str   full text, all pages joined
        result["tables"] — list  pdfplumber tables (may be empty for layers 2/3)
        result["method"] — str   "pdfplumber" | "pymupdf" | "tesseract"
        result["pages"]  — int   number of pages in document
"""
from __future__ import annotations

import logging
import os
import tempfile
from typing import Any

import fitz                                    # PyMuPDF  (pymupdf)
import pdfplumber                              # pdfplumber
import pytesseract                             # pytesseract
from pdf2image import convert_from_bytes       # pdf2image  (needs poppler)

logger = logging.getLogger(__name__)

# ── tunables ──────────────────────────────────────────────────────────────────

# A layer is considered "sufficient" when average non-whitespace chars per page
# is at or above this value.  Raise to be more aggressive about escalating to OCR.
_MIN_CHARS_PER_PAGE: int = 80

# Limit processing to the first N pages (financial reports rarely exceed this).
_MAX_PAGES: int = 80

# DPI used when rasterising pages for Tesseract.  200 is a good balance between
# accuracy and speed; raise to 300 for higher-quality scans.
_OCR_DPI: int = 200

# Tesseract language(s).  rus+eng covers the vast majority of Russian reports.
_TESS_LANG: str = "rus+eng"

# ── helpers ───────────────────────────────────────────────────────────────────

def _chars_per_page(text: str, page_count: int) -> float:
    if page_count == 0:
        return 0.0
    return len(text.replace(" ", "").replace("\n", "")) / page_count


def _is_sufficient(text: str, page_count: int) -> bool:
    return _chars_per_page(text, page_count) >= _MIN_CHARS_PER_PAGE


def _write_tmp(data: bytes, suffix: str) -> str:
    fd, path = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
    except Exception:
        os.close(fd)
        raise
    return path


def _rm(path: str | None) -> None:
    if path:
        try:
            os.unlink(path)
        except OSError:
            pass

# ── Layer 1: pdfplumber ───────────────────────────────────────────────────────

def _layer_pdfplumber(pdf_bytes: bytes) -> tuple[str, list, int]:
    """Always runs.  Returns (text, tables, page_count)."""
    tmp = None
    tables: list = []
    text_parts: list[str] = []
    page_count = 0
    try:
        tmp = _write_tmp(pdf_bytes, ".pdf")
        with pdfplumber.open(tmp) as pdf:
            page_count = len(pdf.pages)
            for page in pdf.pages[:_MAX_PAGES]:
                try:
                    t = page.extract_tables()
                    if t:
                        tables.extend(t)
                    txt = page.extract_text()
                    if txt:
                        text_parts.append(txt)
                except Exception:
                    pass
    except Exception as exc:
        logger.debug("pdfplumber error: %s", exc)
    finally:
        _rm(tmp)
    return "\n".join(text_parts), tables, page_count


# ── Layer 2: PyMuPDF ──────────────────────────────────────────────────────────

def _layer_pymupdf(pdf_bytes: bytes) -> tuple[str, int]:
    """Always runs.  Returns (text, page_count)."""
    text_parts: list[str] = []
    page_count = 0
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        page_count = len(doc)
        for page in doc[:_MAX_PAGES]:
            try:
                txt = page.get_text("text")
                if txt:
                    text_parts.append(txt)
            except Exception:
                pass
        doc.close()
    except Exception as exc:
        logger.debug("PyMuPDF error: %s", exc)
    return "\n".join(text_parts), page_count


# ── Layer 3: Tesseract OCR ────────────────────────────────────────────────────

def _layer_tesseract(pdf_bytes: bytes, page_count: int) -> str:
    """Always runs.  Returns text string.
    Uses pdf2image to rasterise pages, then Tesseract to recognise text."""
    text_parts: list[str] = []
    try:
        images = convert_from_bytes(
            pdf_bytes,
            dpi=_OCR_DPI,
            last_page=_MAX_PAGES,
            fmt="png",
        )
        for img in images:
            try:
                txt = pytesseract.image_to_string(img, lang=_TESS_LANG)
                if txt.strip():
                    text_parts.append(txt)
            except Exception as exc:
                logger.debug("Tesseract page error: %s", exc)
    except Exception as exc:
        logger.warning("Tesseract OCR failed: %s", exc)
    return "\n".join(text_parts)


# ── Public API ────────────────────────────────────────────────────────────────

def extract_pdf(pdf_bytes: bytes) -> dict[str, Any]:
    """Extract text and tables from *pdf_bytes* using a three-layer cascade.

    Steps:
        1. pdfplumber  — text + tables.  If >= MIN_CHARS_PER_PAGE → done.
        2. PyMuPDF     — text only.       If >= MIN_CHARS_PER_PAGE → done
                                           (tables from step 1 are kept).
        3. Tesseract   — OCR via page images.  Always used as final fallback.

    Returns dict with keys: text, tables, method, pages.
    """
    if not pdf_bytes:
        return {"text": "", "tables": [], "method": "empty", "pages": 0}

    # ── Layer 1 ───────────────────────────────────────────────────────────────
    text1, tables, n_pages = _layer_pdfplumber(pdf_bytes)
    if _is_sufficient(text1, n_pages):
        logger.debug("pdf: pdfplumber — %d chars / %d pages", len(text1), n_pages)
        return {"text": text1, "tables": tables, "method": "pdfplumber", "pages": n_pages}

    # ── Layer 2 ───────────────────────────────────────────────────────────────
    text2, n2 = _layer_pymupdf(pdf_bytes)
    n_pages = n_pages or n2
    if _is_sufficient(text2, n_pages):
        logger.debug("pdf: pymupdf — %d chars / %d pages", len(text2), n_pages)
        return {"text": text2, "tables": tables, "method": "pymupdf", "pages": n_pages}

    # ── Layer 3 ───────────────────────────────────────────────────────────────
    logger.debug("pdf: escalating to Tesseract OCR (%d pages)", n_pages)
    text3 = _layer_tesseract(pdf_bytes, n_pages)
    logger.debug("pdf: tesseract — %d chars / %d pages", len(text3), n_pages)
    return {"text": text3, "tables": tables, "method": "tesseract", "pages": n_pages}
