from __future__ import annotations

from pathlib import Path


def pytest_sessionstart(session) -> None:
    Path("reports").mkdir(parents=True, exist_ok=True)

