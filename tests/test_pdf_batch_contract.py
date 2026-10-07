"""Regression tests for submit_pdf_batch and JobManager result handling."""

import json
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from jobs.manager import JobManager  # noqa: E402
import server  # noqa: E402
import pdf_download  # noqa: E402


def test_job_manager_uses_server_interpreter_and_result_file(tmp_path):
    script = tmp_path / "probe.py"
    script.write_text(
        """
import argparse
import json
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--output-dir")
parser.add_argument("--api-keys")
parser.add_argument("--result-file", required=True)
args = parser.parse_args()

with open(args.result_file, "w") as handle:
    json.dump({
        "executable": sys.executable,
        "output_dir": args.output_dir,
        "api_keys": args.api_keys,
    }, handle)
""".strip()
    )

    manager = JobManager(jobs_dir=tmp_path / "jobs")
    submitted = manager.submit_job(
        str(script),
        args={"output_dir": str(tmp_path / "downloads"), "api_keys": None},
        result_file_arg="result_file",
    )
    job_id = submitted["job_id"]

    for _ in range(50):
        status = manager.get_job_status(job_id)
        if status["status"] in {"completed", "failed"}:
            break
        time.sleep(0.1)

    assert status["status"] == "completed"
    result = manager.get_job_result(job_id)
    assert result["status"] == "success"
    assert result["result"]["executable"] == sys.executable
    assert result["result"]["output_dir"] == str(tmp_path / "downloads")


def test_submit_pdf_batch_passes_supported_cli_arguments():
    with patch.object(server.job_manager, "submit_job", return_value={"status": "submitted"}) as mocked:
        server.submit_pdf_batch(
            ["10.48550/arXiv.2207.03928"],
            output_dir="/tmp/papers",
            api_keys_file="/tmp/api-keys.txt",
        )

    call = mocked.call_args.kwargs
    assert call["args"]["input"] == "10.48550/arXiv.2207.03928"
    assert call["args"]["output_dir"] == "/tmp/papers"
    assert call["args"]["api_keys"] == "/tmp/api-keys.txt"
    assert call["result_file_arg"] == "result_file"
    assert "output_path" not in call["args"]


def test_pdf_download_cli_exposes_batch_and_result_arguments():
    result = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "pdf_download.py"), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "--output-dir" in result.stdout
    assert "--result-file" in result.stdout


def test_pdf_download_cli_accepts_comma_separated_doi_list(tmp_path):
    result_payload = {
        "result": [],
        "output_file": str(tmp_path),
        "metadata": {},
        "summary": {
            "status": "success",
            "total_papers": 2,
            "successful": 0,
            "failed": 0,
            "no_content": 0,
            "pdf_count": 0,
            "xml_count": 0,
        },
    }
    argv = [
        "pdf_download.py",
        "--input",
        "10.1/one,10.2/two",
        "--output-dir",
        str(tmp_path),
    ]

    with patch.object(sys, "argv", argv), patch.object(
        pdf_download, "run_pdf_download", return_value=result_payload
    ) as mocked:
        exit_code = pdf_download.main()

    assert exit_code == 0
    assert mocked.call_args.kwargs["input_data"] == ["10.1/one", "10.2/two"]


def test_pdf_download_output_dir_wraps_single_doi_as_batch(tmp_path):
    payload = {
        "result": [],
        "output_file": str(tmp_path),
        "metadata": {},
        "summary": {
            "status": "success",
            "total_papers": 1,
            "successful": 1,
            "failed": 0,
            "no_content": 0,
            "pdf_count": 1,
            "xml_count": 0,
        },
    }
    argv = [
        "pdf_download.py",
        "--input",
        "10.1371/journal.pone.0000308",
        "--output-dir",
        str(tmp_path),
    ]

    with patch.object(sys, "argv", argv), patch.object(
        pdf_download, "run_pdf_download", return_value=payload
    ) as mocked:
        exit_code = pdf_download.main()

    assert exit_code == 0
    assert mocked.call_args.kwargs["input_data"] == [
        "10.1371/journal.pone.0000308"
    ]
