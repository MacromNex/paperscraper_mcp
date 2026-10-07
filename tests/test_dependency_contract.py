"""Regression tests for the documented runtime dependency contract."""

from importlib.metadata import version


def test_fastmcp_version_matches_supported_floor():
    assert version("fastmcp") == "3.4.0"


def test_citation_dependencies_import():
    import paperscraper.citations  # noqa: F401
