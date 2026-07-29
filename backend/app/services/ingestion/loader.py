"""
loader.py — Stage 1 of the ingestion pipeline.

Converts a raw file (or URL) into a list of plain-text pages/sections.
Each loader returns:  list[dict]  →  [{"text": str, "page": int, "source": str}, ...]
"""

import io
import re
from pathlib import Path
from typing import Any

import httpx
from bs4 import BeautifulSoup


# ── Dispatcher ────────────────────────────────────────────────────────────────

def load_document(file_path: str | None, file_type: str, source_url: str | None = None) -> list[dict[str, Any]]:
    """
    Route to the correct loader based on file_type.
    Returns a list of page dicts: {"text": str, "page": int, "source": str}
    """
    ft = file_type.lower().strip(".")

    if source_url and ft == "url":
        return load_url(source_url)

    if file_path is None:
        raise ValueError("file_path is required for non-URL document types")

    loaders = {
        "pdf":  load_pdf,
        "docx": load_docx,
        "doc":  load_docx,
        "pptx": load_pptx,
        "ppt":  load_pptx,
        "xlsx": load_excel,
        "xls":  load_excel,
        "csv":  load_csv,
        "txt":  load_text,
        "md":   load_text,
        "markdown": load_text,
    }

    loader_fn = loaders.get(ft)
    if loader_fn is None:
        raise ValueError(f"Unsupported file type: {file_type!r}")

    return loader_fn(file_path)


# ── PDF ───────────────────────────────────────────────────────────────────────

def load_pdf(file_path: str) -> list[dict[str, Any]]:
    """Extract text from each page of a PDF using pypdf."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            text = _clean(text)
            if text:
                pages.append({"text": text, "page": i + 1, "source": Path(file_path).name})
        return pages if pages else [{"text": "", "page": 1, "source": Path(file_path).name}]
    except Exception as e:
        raise RuntimeError(f"PDF load failed for {file_path}: {e}") from e


# ── DOCX ──────────────────────────────────────────────────────────────────────

def load_docx(file_path: str) -> list[dict[str, Any]]:
    """Extract text from a Word document paragraph by paragraph."""
    try:
        from docx import Document
        doc = Document(file_path)
        text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        text = _clean(text)
        return [{"text": text, "page": 1, "source": Path(file_path).name}]
    except Exception as e:
        raise RuntimeError(f"DOCX load failed for {file_path}: {e}") from e


# ── PPTX ──────────────────────────────────────────────────────────────────────

def load_pptx(file_path: str) -> list[dict[str, Any]]:
    """Extract text from each slide of a PowerPoint file."""
    try:
        from pptx import Presentation
        prs = Presentation(file_path)
        pages = []
        for i, slide in enumerate(prs.slides):
            texts = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and getattr(shape, "text").strip():
                    texts.append(getattr(shape, "text").strip())
            text = _clean("\n".join(texts))
            if text:
                pages.append({"text": text, "page": i + 1, "source": Path(file_path).name})
        return pages if pages else [{"text": "", "page": 1, "source": Path(file_path).name}]
    except Exception as e:
        raise RuntimeError(f"PPTX load failed for {file_path}: {e}") from e


# ── CSV ───────────────────────────────────────────────────────────────────────

def load_csv(file_path: str) -> list[dict[str, Any]]:
    """Convert CSV to a markdown-like table representation."""
    try:
        import pandas as pd
        df = pd.read_csv(file_path, dtype=str).fillna("")
        # Convert to a readable string
        text = df.to_string(index=False)
        return [{"text": _clean(text), "page": 1, "source": Path(file_path).name}]
    except Exception as e:
        raise RuntimeError(f"CSV load failed for {file_path}: {e}") from e


# ── Excel ─────────────────────────────────────────────────────────────────────

def load_excel(file_path: str) -> list[dict[str, Any]]:
    """Convert each Excel sheet to a readable text block."""
    try:
        import pandas as pd
        xl = pd.ExcelFile(file_path)
        pages = []
        for i, sheet_name in enumerate(xl.sheet_names):
            df: Any = xl.parse(sheet_name, dtype=str)
            if hasattr(df, "fillna"):
                df = df.fillna("")
                text = f"Sheet: {sheet_name}\n" + df.to_string(index=False)
            else:
                text = f"Sheet: {sheet_name}\n"
            pages.append({"text": _clean(text), "page": i + 1, "source": Path(file_path).name})
        return pages if pages else [{"text": "", "page": 1, "source": Path(file_path).name}]
    except Exception as e:
        raise RuntimeError(f"Excel load failed for {file_path}: {e}") from e


# ── Plain text / Markdown ─────────────────────────────────────────────────────

def load_text(file_path: str) -> list[dict[str, Any]]:
    """Read plain text or Markdown file as a single block."""
    try:
        text = Path(file_path).read_text(encoding="utf-8", errors="replace")
        return [{"text": _clean(text), "page": 1, "source": Path(file_path).name}]
    except Exception as e:
        raise RuntimeError(f"Text load failed for {file_path}: {e}") from e


# ── URL ───────────────────────────────────────────────────────────────────────

def load_url(url: str) -> list[dict[str, Any]]:
    """Fetch a web page and extract its visible text via BeautifulSoup."""
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (compatible; AI-Knowledge-Assistant/1.0)"
            )
        }
        response = httpx.get(url, headers=headers, timeout=30, follow_redirects=True)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove boilerplate tags
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
            tag.decompose()

        # Try to get article/main content first, fall back to body
        main = soup.find("article") or soup.find("main") or soup.find("body")
        text = main.get_text(separator="\n") if main else soup.get_text(separator="\n")
        text = _clean(text)

        return [{"text": text, "page": 1, "source": url}]
    except httpx.HTTPError as e:
        raise RuntimeError(f"URL fetch failed for {url}: {e}") from e
    except Exception as e:
        raise RuntimeError(f"URL parse failed for {url}: {e}") from e


# ── Helpers ───────────────────────────────────────────────────────────────────

def _clean(text: str) -> str:
    """Normalise whitespace and remove control characters."""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)   # control chars
    text = re.sub(r"\r\n|\r", "\n", text)                             # normalise newlines
    text = re.sub(r"\n{3,}", "\n\n", text)                            # collapse blank lines
    text = re.sub(r"[ \t]{2,}", " ", text)                            # collapse spaces
    return text.strip()
