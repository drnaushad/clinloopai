"""Opt-in preflight for publication regression suites."""

import pytest
from .gate import verify


def pytest_sessionstart(session):
    try:
        verify()
    except Exception:
        raise pytest.UsageError("Unverified study files") from None


def pytest_report_header(config):
    return "ClinLoopAI synthetic-only evidence verified. Clinical gates remain closed."
