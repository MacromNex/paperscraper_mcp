"""Static checks that live PDF E2E tests use a verified open-access fixture."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_integration_uses_verified_open_access_doi():
    source = (PROJECT_ROOT / "tests" / "run_integration_tests.py").read_text()
    assert '"doi_list": ["10.1371/journal.pone.0000308"]' in source


def test_real_world_pdf_batch_uses_verified_open_access_dois():
    source = (PROJECT_ROOT / "tests" / "real_world_scenarios.py").read_text()
    assert "10.1371/journal.pone.0000308" in source
    assert "10.1371/journal.pone.0280000" in source
