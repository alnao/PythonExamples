"""Funzioni di testo condivise (prima esistevano due slugify con comportamenti diversi)."""

import re


def slugify(text: str | None, default: str = "") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(text or "").lower()).strip("-")
    return slug or default


def tail(text: str | None, lines: int = 100) -> str:
    """Ultime righe di un testo (output di comandi da riportare nei prompt e nei log)."""
    return "\n".join((text or "").splitlines()[-lines:])


def commit_message(prefix: str | None, body: str | None, suffix: str | None) -> str:
    """Messaggio di commit "<prefix>: <body><suffix>" senza spazi doppi o parti vuote."""
    message = (body or "").strip() or "aggiornamento"
    if prefix and prefix.strip():
        message = f"{prefix.strip()}: {message}"
    if suffix and suffix.strip():
        message = f"{message}{suffix.rstrip()}"
    return re.sub(r" {2,}", " ", message)
