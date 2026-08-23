"""Fixtures compartidas del suite de tests."""

from __future__ import annotations

import pytest


@pytest.fixture
def dummy_running_config() -> str:
    """Texto mínimo de configuración para mocks.

    Returns:
        Cadena de ejemplo.
    """
    return "hostname srl1\n"
