"""Static checks for the documented installation workflow."""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
README = (PROJECT_ROOT / "README.md").read_text()


def test_readme_has_no_machine_specific_mount_paths():
    assert "/mnt/data/" not in README


def test_readme_uses_working_claude_code_install_command():
    assert 'claude mcp add paperscraper -- "$(pwd)/env/bin/python" "$(pwd)/src/server.py"' in README
    assert "fastmcp install src/server.py --name" not in README


def test_readme_points_to_the_real_upstream_repository():
    assert "https://github.com/jannisborn/paperscraper" in README
    assert "github.com/blackadad/paperscraper" not in README


def test_readme_does_not_require_the_historical_environment_report():
    assert "strictly follow the information in `reports/step3_environment.md`" not in README


def test_readme_uses_valid_fastmcp_dev_command():
    assert "fastmcp dev inspector src/server.py" in README
    assert "fastmcp dev src/server.py" not in README


def test_readme_pubmed_config_example_uses_date_field():
    assert '"pubdate"' not in README
    assert '"date"' in README


def test_readme_pdf_examples_use_verified_open_access_fixture():
    assert "10.1371/journal.pone.0000308" in README
    assert "examples/data/open_access_papers.jsonl" in README
    fixture = PROJECT_ROOT / "examples" / "data" / "open_access_papers.jsonl"
    assert fixture.exists()
    assert len(fixture.read_text().splitlines()) == 2


def test_runtime_examples_do_not_use_pubdate():
    for relative_path in (
        "examples/use_case_1_pubmed_search.py",
        "scripts/pubmed_search.py",
        "configs/pubmed_search_config.json",
    ):
        assert "pubdate" not in (PROJECT_ROOT / relative_path).read_text()


def test_readme_uses_safe_job_cleanup_workflow():
    assert "scripts/cleanup_jobs.py" in README
    assert "--dry-run" in README
    assert "rm -rf jobs/" not in README
