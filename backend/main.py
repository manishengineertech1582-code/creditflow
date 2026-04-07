"""ASGI entrypoint for the CreditFlow backend runtime."""

from __future__ import annotations

import sys
from pathlib import Path


def _ensure_workspace_site_packages() -> None:
    """Expose repo-local virtualenv packages when the host interpreter needs them."""

    repo_root = Path(__file__).resolve().parent.parent
    for candidate in (
        repo_root / ".venv" / "Lib" / "site-packages",
        repo_root / ".venv" / "lib" / "site-packages",
    ):
        candidate_str = str(candidate)
        if candidate.exists() and candidate_str not in sys.path:
            sys.path.insert(0, candidate_str)


_ensure_workspace_site_packages()

from backend.api.app import create_app

app = create_app()
