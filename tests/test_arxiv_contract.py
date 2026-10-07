"""Regression tests for arXiv category and sorting arguments."""

from pathlib import Path
import sys
from unittest.mock import patch

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import arxiv_search  # noqa: E402


def test_category_is_combined_with_keywords():
    with patch.object(
        arxiv_search,
        "get_arxiv_papers_api",
        return_value=pd.DataFrame([{"title": "paper"}]),
    ) as mocked:
        arxiv_search.run_arxiv_search(
            "machine learning",
            config={"category": "cs.LG", "max_papers": 5},
        )

    assert mocked.call_args.args[0] == "(all:machine learning) AND (cat:cs.LG)"


def test_sort_by_is_translated_to_search_options():
    with patch.object(
        arxiv_search,
        "get_arxiv_papers_api",
        return_value=pd.DataFrame([{"title": "paper"}]),
    ) as mocked:
        arxiv_search.run_arxiv_search(
            "machine learning",
            config={"sort_by": "submittedDate", "max_papers": 5},
        )

    sort_by = mocked.call_args.kwargs["search_options"]["sort_by"]
    assert sort_by.name == "SubmittedDate"
