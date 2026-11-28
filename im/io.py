"""Read resume text from .txt, .pdf, or .docx files (or uploaded bytes)."""
import io
from pathlib import Path


def read_text(data: bytes, filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader
        return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages)
    if suffix == ".docx":
        import docx
        return "\n".join(p.text for p in docx.Document(io.BytesIO(data)).paragraphs)
    return data.decode("utf-8", errors="replace")


def read_path(path) -> str:
    p = Path(path)
    return read_text(p.read_bytes(), p.name)
