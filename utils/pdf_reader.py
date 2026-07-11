from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import BinaryIO

import pdfplumber


def extract_text_from_pdf(file: BinaryIO | BytesIO | str | Path) -> str:
    """Extract readable text from an uploaded or local PDF file."""
    chunks: list[str] = []
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if text.strip():
                chunks.append(text.strip())
    return clean_text("\n\n".join(chunks))


def clean_text(text: str) -> str:
    """Normalize whitespace without destroying useful resume wording."""
    lines = [" ".join(line.split()) for line in text.replace("\x00", " ").splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned.strip()


def read_uploaded_pdf(uploaded_file) -> tuple[str, str]:
    """Return file name and extracted text from a Streamlit uploaded file."""
    uploaded_file.seek(0)
    return uploaded_file.name, extract_text_from_pdf(BytesIO(uploaded_file.read()))
