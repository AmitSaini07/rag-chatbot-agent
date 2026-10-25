"""
Document loader
---------------
Turns an uploaded file (txt, md, pdf, docx, json, csv) into plain text.
The LLM later reads that text and extracts structured data from it.
"""
import io
from pathlib import Path

SUPPORTED = {".txt", ".md", ".pdf", ".docx", ".json", ".csv"}


def extract_text(filename: str, data: bytes) -> str:
    """Convert file bytes into text based on the file extension."""
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED:
        raise ValueError(f"Unsupported file type '{ext}'. Use one of: {sorted(SUPPORTED)}")

    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()

    if ext == ".docx":
        from docx import Document

        doc = Document(io.BytesIO(data))
        lines = [p.text for p in doc.paragraphs]
        for table in doc.tables:  # client data is often kept in tables
            for row in table.rows:
                lines.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(lines).strip()

    return data.decode("utf-8", errors="ignore").strip()  # txt, md, json, csv


def load_file(path: str) -> str:
    """Read a file from disk (used by the CLI)."""
    p = Path(path)
    return extract_text(p.name, p.read_bytes())
