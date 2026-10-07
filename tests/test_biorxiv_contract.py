"""Regression tests for bioRxiv dump handling."""

from pathlib import Path
import subprocess
import sys
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import biorxiv_search  # noqa: E402


def test_missing_dump_has_actionable_error(tmp_path):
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
