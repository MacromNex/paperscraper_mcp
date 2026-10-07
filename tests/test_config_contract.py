"""Regression tests for the documented nested configuration files."""

from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import arxiv_search  # noqa: E402
import biorxiv_search  # noqa: E402
import citation_retrieval  # noqa: E402
import impact_factor_lookup  # noqa: E402
import pdf_download  # noqa: E402
import pubmed_search  # noqa: E402


def test_pubmed_nested_config_is_applied():
    with patch.object(
        pubmed_search,
        "get_pubmed_papers",
        return_value=pd.DataFrame([{"title": "paper"}]),
    ) as mocked:
        pubmed_search.run_pubmed_search(
            "CRISPR",
            config={"search": {"max_papers": 7, "fields": ["title", "date"]}},
        )

    assert mocked.call_args.kwargs["max_results"] == 7
    assert mocked.call_args.kwargs["fields"] == ["title", "date"]


def test_arxiv_nested_config_is_applied():
    with patch.object(
        arxiv_search,
        "get_arxiv_papers_api",
        return_value=pd.DataFrame([{"title": "paper"}]),
    ) as mocked:
        arxiv_search.run_arxiv_search(
            "machine learning",
            config={"search": {"max_papers": 7, "backend": "api"}},
        )

    assert mocked.call_args.kwargs["max_results"] == 7


def test_biorxiv_nested_config_is_applied(tmp_path):
    search_result = {
        "status": "success",
        "server": "biorxiv",
        "output_file": str(tmp_path / "papers.jsonl"),
        "papers_count": 0,
    }
    with patch.object(biorxiv_search, "search_preprints", return_value=search_result) as mocked:
        biorxiv_search.run_biorxiv_search(
            "CRISPR",
            output_file=tmp_path / "papers.jsonl",
            config={"search": {"max_papers": 7}},
        )

    assert mocked.call_args.kwargs["max_papers"] == 7


def test_citation_nested_config_is_applied():
    with patch.object(citation_retrieval, "process_batch_list", return_value=[]) as mocked:
        citation_retrieval.run_citation_retrieval(
            [{"doi": "10.1/example"}],
            config={"rate_limiting": {"delay_seconds": 2.5}},
        )

    assert mocked.call_args.kwargs["delay"] == 2.5


def test_impact_factor_nested_config_is_applied():
    fake_impactor = SimpleNamespace(search=MagicMock(return_value=[]))
    with patch.object(impact_factor_lookup, "Impactor", return_value=fake_impactor):
        impact_factor_lookup.run_impact_factor_lookup(
            "Nature",
            config={"search": {"threshold": 90}},
        )

    assert fake_impactor.search.call_args.kwargs["threshold"] == 90


def test_pdf_nested_config_is_applied(tmp_path):
    with patch.object(pdf_download, "process_batch_download", return_value=[]) as mocked:
        pdf_download.run_pdf_download(
            ["10.1/example"],
            output_path=tmp_path,
            config={"download": {"rate_limit_delay": 3.5}},
        )

    assert mocked.call_args.kwargs["delay"] == 3.5


def test_biorxiv_cli_uses_configured_default_server(tmp_path):
    config_file = tmp_path / "biorxiv.json"
    config_file.write_text('{"search": {"default_server": "medrxiv"}}')
    success = {
        "status": "success",
        "result": {},
        "output_file": None,
        "summary": {"status": "success", "total_papers": 0},
    }
    argv = [
        "biorxiv_search.py",
        "--input",
        "COVID-19",
        "--config",
        str(config_file),
    ]

    with patch.object(sys, "argv", argv), patch.object(
        biorxiv_search, "run_biorxiv_search", return_value=success
    ) as mocked:
        exit_code = biorxiv_search.main()

    assert exit_code == 0
    assert mocked.call_args.kwargs["server"] == "medrxiv"


def test_citation_title_falls_back_to_semantic_scholar():
    with patch.object(
        citation_retrieval,
        "get_citations_from_title_openalex",
        return_value=26828,
    ) as openalex, patch.object(
        citation_retrieval, "SemanticScholar"
    ) as semantic_scholar, patch.object(
        citation_retrieval, "get_citations_from_title"
    ) as google_scholar:
        result = citation_retrieval.process_single_paper("Attention Is All You Need")

    assert result["status"] == "success"
    assert result["citations"] == 26828
    openalex.assert_called_once_with("Attention Is All You Need")
    semantic_scholar.assert_not_called()
    google_scholar.assert_not_called()


def test_citation_title_uses_semantic_scholar_when_openalex_fails():
    paper = type("Paper", (), {"citationCount": 195475})()

    class FakeSemanticScholar:
        def search_paper(self, title, limit=1, fields=None):
            assert title == "Attention Is All You Need"
            assert limit == 1
            return [paper]

    with patch.object(
        citation_retrieval,
        "get_citations_from_title_openalex",
        side_effect=RuntimeError("OpenAlex unavailable"),
    ), patch.object(
        citation_retrieval, "SemanticScholar", FakeSemanticScholar
    ), patch.object(
        citation_retrieval, "get_citations_from_title"
    ) as google_scholar:
        result = citation_retrieval.process_single_paper("Attention Is All You Need")

    assert result["status"] == "success"
    assert result["citations"] == 195475
    google_scholar.assert_not_called()
