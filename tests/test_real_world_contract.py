"""Regression tests for real-world scenario pass/fail semantics."""

import asyncio
import importlib.util
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch


PROJECT_ROOT = Path(__file__).resolve().parent.parent
module_path = PROJECT_ROOT / "tests" / "real_world_scenarios.py"
spec = importlib.util.spec_from_file_location("real_world_scenarios", module_path)
real_world = importlib.util.module_from_spec(spec)
spec.loader.exec_module(real_world)


class TextContent:
    def __init__(self, payload):
        self.text = json.dumps(payload)


class ToolResult:
    def __init__(self, payload):
        self.content = [TextContent(payload)]


def test_covid_scenario_fails_when_required_preprint_search_fails():
    responses = [
        ToolResult(
            {
                "status": "success",
                "summary": {"status": "success", "total_papers": 1},
                "result": [{"doi": "10.1/example"}],
            }
        ),
        ToolResult(
            {
                "status": "success",
                "summary": {
                    "status": "error",
                    "error_type": "no_dump",
                    "error": "No dump found for biorxiv",
                },
                "result": {"status": "error"},
            }
        ),
        ToolResult(
            {
                "status": "success",
                "summary": {"status": "success"},
                "result": [{"citations": 10, "status": "success"}],
            }
        ),
        ToolResult(
            {
                "status": "success",
                "summary": {"status": "success", "total_matches": 1},
                "result": [{"journal": "Nature", "factor": 50.0}],
            }
        ),
    ]

    async def fake_call_tool(*args, **kwargs):
        return responses.pop(0)

    tester = real_world.RealWorldTester()
    with patch.object(real_world.mcp, "call_tool", new=AsyncMock(side_effect=fake_call_tool)):
        passed = asyncio.run(tester.scenario_covid_research())

    assert passed is False


def test_batch_scenario_fails_while_job_is_not_complete():
    responses = [
        ToolResult({"status": "submitted", "job_id": "job-1"}),
        *[ToolResult({"status": "running", "job_id": "job-1"}) for _ in range(5)],
        ToolResult({"status": "success", "log_lines": ["running"]}),
        ToolResult({"status": "success", "jobs": [], "total": 0}),
    ]

    async def fake_call_tool(*args, **kwargs):
        return responses.pop(0)

    tester = real_world.RealWorldTester()
    with patch.object(real_world.mcp, "call_tool", new=AsyncMock(side_effect=fake_call_tool)), patch.object(
        real_world.asyncio, "sleep", new=AsyncMock()
    ):
        passed = asyncio.run(tester.scenario_batch_processing())

    assert passed is False
