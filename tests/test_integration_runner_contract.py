"""Regression tests for integration runner pass/fail semantics."""

import asyncio
import importlib.util
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch


PROJECT_ROOT = Path(__file__).resolve().parent.parent
module_path = PROJECT_ROOT / "tests" / "run_integration_tests.py"
spec = importlib.util.spec_from_file_location("run_integration_tests", module_path)
runner_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner_module)


class TextContent:
    def __init__(self, payload):
        self.text = json.dumps(payload)


class ToolResult:
    def __init__(self, payload):
        self.content = [TextContent(payload)]


def test_sync_tool_error_payload_is_not_reported_as_success():
    runner = runner_module.MCPTestRunner("src/server.py")
    error_result = ToolResult({"status": "error", "error": "missing dump"})

    with patch.object(runner_module.mcp, "call_tool", new=AsyncMock(return_value=error_result)):
        passed = asyncio.run(runner.test_sync_tool("search_biorxiv", {"keywords": "CRISPR"}))

    assert passed is False
    assert runner.results["tests"]["sync_tool_search_biorxiv"]["status"] == "failed"


def test_failed_submit_job_is_not_reported_as_success():
    runner = runner_module.MCPTestRunner("src/server.py")
    responses = [
        ToolResult({"status": "submitted", "job_id": "job-1"}),
        ToolResult({"status": "failed", "job_id": "job-1", "error": "exit 1"}),
        ToolResult({"status": "error", "error": "Job not completed"}),
        ToolResult({"status": "success", "log_lines": ["failed"]}),
    ]

    async def fake_call_tool(*args, **kwargs):
        return responses.pop(0)

    with patch.object(runner_module.mcp, "call_tool", new=AsyncMock(side_effect=fake_call_tool)), patch.object(
        runner_module.asyncio, "sleep", new=AsyncMock()
    ):
        passed = asyncio.run(
            runner.test_submit_workflow("submit_pdf_batch", {"doi_list": ["10.1/x"]})
        )

    assert passed is False
    result = runner.results["tests"]["submit_workflow_submit_pdf_batch"]
    assert result["status"] == "failed"
    assert result["final_status"] == "failed"
    assert result["result_available"] is False


def test_expected_no_dump_also_accepts_a_successful_local_search():
    runner = runner_module.MCPTestRunner("src/server.py")
    success_result = ToolResult(
        {
            "status": "success",
            "summary": {"status": "success", "total_papers": 1},
            "result": [{"title": "paper"}],
        }
    )

    with patch.object(runner_module.mcp, "call_tool", new=AsyncMock(return_value=success_result)):
        passed = asyncio.run(
            runner.test_sync_tool("search_biorxiv", {"keywords": "CRISPR"}, "no_dump")
        )

    assert passed is True
