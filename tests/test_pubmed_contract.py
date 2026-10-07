"""Regression tests for the PubMed script's documented search contract."""

from pathlib import Path
import sys
from unittest.mock import patch

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import pubmed_search  # noqa: E402


def test_date_filters_are_applied_without_output_file():
    with patch.object(
        pubmed_search,
        "get_pubmed_papers",
        return_value=pd.DataFrame([{"title": "paper"}]),
    ) as mocked:
        pubmed_search.run_pubmed_search(
            "CRISPR",
            config={"start_date": "2023-01-01", "end_date": "2024-12-31"},
        )

    query = mocked.call_args.args[0]
    assert '"2023/01/01"[Date - Create]' in query
    assert '"2024/12/31"[Date - Create]' in query


def test_default_fields_use_upstream_date_field():
    with patch.object(
        pubmed_search,
        "get_pubmed_papers",
        return_value=pd.DataFrame([{"title": "paper"}]),
    ) as mocked:
        pubmed_search.run_pubmed_search("CRISPR")

    assert "date" in mocked.call_args.kwargs["fields"]
    assert "pubdate" not in mocked.call_args.kwargs["fields"]
