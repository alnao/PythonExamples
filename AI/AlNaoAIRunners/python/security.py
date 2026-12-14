"""Controlli di sicurezza sui percorsi che arrivano dal form web."""

from pathlib import Path

from python.config import project_path, settings


class UnsafePathError(ValueError):
    pass


def resolve_base_dir(value: str | None) -> Path:
    """Cartella base del piano, accettata solo dentro ALLOWED_WORKSPACE_ROOT.

    La cartella arriva dal form web e il runner ci clona il repository (e con "Cancella
    sorgente" ne cancella il workspace): un percorso sbagliato non deve poter toccare altro.
    """
    cfg = settings()
    root = cfg.allowed_workspace_root.resolve()
    path = (project_path(value) if value and value.strip() else cfg.base_workspace_dir).resolve()
    if path != root and root not in path.parents:
        raise UnsafePathError(
            f"La cartella '{path}' non è dentro ALLOWED_WORKSPACE_ROOT ({root}): "
            "scegli una cartella lì dentro o cambia ALLOWED_WORKSPACE_ROOT nel .env"
        )
    return path


def workspace_path(base_dir: Path) -> Path:
    """Cartella del clone del repository dentro la cartella base del piano."""
    return base_dir / settings().repo_workspace_dir_name
