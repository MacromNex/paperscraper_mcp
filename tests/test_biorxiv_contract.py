"""Regression tests for bioRxiv dump handling."""

from pathlib import Path
import subprocess
import sys
import types
from unittest.mock import patch

import pytest
from paperscraper.xrxiv.xrxiv_query import XRXivQuery


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import biorxiv_search  # noqa: E402


def test_missing_dump_has_actionable_error(tmp_path):
    fake_module = types.ModuleType("paperscraper.load_dumps")
    fake_module.QUERY_FN_DICT = {}
    with patch.dict(sys.modules, {"paperscraper.load_dumps": fake_module}):
        result = biorxiv_search.run_biorxiv_search(
            "CRISPR",
            server="biorxiv",
            output_file=tmp_path / "papers.jsonl",
            config={"download_dumps_if_missing": False},
        )

    assert result["summary"]["error_type"] == "no_dump"
    assert "download-dumps" in result["summary"]["error"]


def test_missing_dump_download_is_opt_in(tmp_path):
    missing = {
        "status": "error",
        "error_type": "no_dump",
        "error": "No dump found for biorxiv",
    }
    success = {
        "status": "success",
        "server": "biorxiv",
        "output_file": str(tmp_path / "papers.jsonl"),
        "papers_count": 0,
    }

    with patch.object(
        biorxiv_search, "search_preprints", side_effect=[missing, success]
    ) as search, patch.object(
        biorxiv_search, "download_server_dumps", return_value={"biorxiv": "success"}
    ) as download:
        biorxiv_search.run_biorxiv_search(
            "CRISPR",
            server="biorxiv",
            output_file=tmp_path / "papers.jsonl",
            config={"download_dumps_if_missing": True},
        )

    download.assert_called_once_with(["biorxiv"])
    assert search.call_count == 2


def test_cli_exposes_download_disable_switch():
    result = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "biorxiv_search.py"), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "--download-if-missing" in result.stdout
    assert "--no-download-if-missing" in result.stdout


@pytest.mark.parametrize("server", ["biorxiv", "medrxiv", "chemrxiv"])
def test_search_preprints_limits_synthetic_dump(tmp_path, server):
    dump = tmp_path / f"{server}_dump.jsonl"
    dump.write_text(
        "\n".join(
            [
                '{"title": "CRISPR paper one", "doi": "10.1/one", "authors": "A", "abstract": "a", "date": "2024-01-01", "journal": "bioRxiv"}',
                '{"title": "CRISPR paper two", "doi": "10.1/two", "authors": "B", "abstract": "b", "date": "2024-02-01", "journal": "bioRxiv"}',
                '{"title": "unrelated paper", "doi": "10.1/three", "authors": "C", "abstract": "c", "date": "2024-03-01", "journal": "bioRxiv"}',
            ]
        )
        + "\n"
    )
    output = tmp_path / "papers.jsonl"
    query = XRXivQuery(str(dump))
    fake_module = types.ModuleType("paperscraper.load_dumps")
    fake_module.QUERY_FN_DICT = {
        server: query.search_keywords,
    }

    with patch.dict(sys.modules, {"paperscraper.load_dumps": fake_module}):
        result = biorxiv_search.search_preprints(
            server, [["CRISPR"]], str(output), max_papers=2
        )

    assert result["status"] == "success"
    assert result["papers_count"] == 2
    assert len(output.read_text().splitlines()) == 2
    assert "unrelated" not in output.read_text()


def test_run_biorxiv_search_passes_max_papers(tmp_path):
    with patch.object(
        biorxiv_search,
        "search_preprints",
        return_value={
            "status": "success",
            "server": "biorxiv",
            "output_file": str(tmp_path / "papers.jsonl"),
            "papers_count": 1,
        },
    ) as search:
        biorxiv_search.run_biorxiv_search(
            "CRISPR",
            server="biorxiv",
            output_file=tmp_path / "papers.jsonl",
            config={"max_papers": 1},
        )

    assert search.call_args.kwargs["max_papers"] == 1


def test_cli_exposes_max_papers():
    result = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "biorxiv_search.py"), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "--max-papers" in result.stdout


def test_search_preprints_ignores_blank_output(tmp_path):
    output = tmp_path / "empty.jsonl"
    fake_module = types.ModuleType("paperscraper.load_dumps")
    fake_module.QUERY_FN_DICT = {
        "chemrxiv": lambda keywords, output_filepath: open(
            output_filepath, "w"
        ).write("\n"),
    }

    with patch.dict(sys.modules, {"paperscraper.load_dumps": fake_module}):
        result = biorxiv_search.search_preprints(
            "chemrxiv", [["drug discovery"]], str(output), max_papers=25
        )

    assert result["status"] == "success"
    assert result["papers_count"] == 0


def test_summary_treats_blank_output_as_zero_papers(tmp_path):
    output = tmp_path / "empty.jsonl"
    output.write_text("\n")

    summary = biorxiv_search.save_results_summary(output, "chemrxiv")

    assert summary["status"] == "success"
    assert summary["total_papers"] == 0
    assert "sample_title" not in summary
