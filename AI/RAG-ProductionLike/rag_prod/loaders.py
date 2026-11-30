from pathlib import Path


def load_text_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix not in {".txt", ".md", ".csv"}:
        raise ValueError("Formati supportati: TXT, MD, CSV")
    return path.read_text(encoding="utf-8")


def load_pdf_bytes(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("Installare pypdf per l'ingestion PDF") from exc
    import io

    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages)
