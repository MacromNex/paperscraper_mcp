"""Regression tests for MCP top-level error envelopes."""

from pathlib import Path
import sys
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import server  # noqa: E402
import arxiv_search  # noqa: E402
import biorxiv_search  # noqa: E402
import citation_retrieval  # noqa: E402
import impact_factor_lookup  # noqa: E402
import pdf_download  # noqa: E402
import pubmed_search  # noqa: E402


ERROR_RESULT = {
    "result": None,
    "output_file": None,
    "summary": {"status": "error", "error": "upstream failed"},
}


def assert_error_envelope(result):
    assert result["status"] == "error"
    assert result["error"] == "upstream failed"
    assert result["summary"]["status"] == "error"


def test_search_pubmed_propagates_error_status():
    with patch.object(pubmed_search, "run_pubmed_search", return_value=ERROR_RESULT):
        assert_error_envelope(server.search_pubmed("query"))


def test_search_arxiv_propagates_error_status():
    with patch.object(arxiv_search, "run_arxiv_search", return_value=ERROR_RESULT):
        assert_error_envelope(server.search_arxiv("query"))


def test_search_biorxiv_propagates_error_status():
    with patch.object(biorxiv_search, "run_biorxiv_search", return_value=ERROR_RESULT):
        assert_error_envelope(server.search_biorxiv("keywords"))


def test_get_citations_propagates_error_status():
    with patch.object(citation_retrieval, "run_citation_retrieval", return_value=ERROR_RESULT):
        assert_error_envelope(server.get_citations("10.1/example"))


def test_impact_factor_propagates_error_status():
    with patch.object(impact_factor_lookup, "run_impact_factor_lookup", return_value=ERROR_RESULT):
        assert_error_envelope(server.lookup_impact_factor("Nature"))


def test_pdf_download_propagates_error_status():
    with patch.object(pdf_download, "run_pdf_download", return_value=ERROR_RESULT):
        assert_error_envelope(server.download_single_pdf("10.1/example"))
