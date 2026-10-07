#!/usr/bin/env python3
"""Automated integration test runner for MCP server."""

import json
import subprocess
import asyncio
import time
from datetime import datetime
from pathlib import Path
import sys
from typing import Optional

# Add paths for imports
script_dir = Path(__file__).parent.resolve()
project_root = script_dir.parent
sys.path.insert(0, str(project_root / "src"))

from server import mcp


class MCPTestRunner:
    def __init__(self, server_path: str):
        self.server_path = Path(server_path)
        self.results = {
            "test_date": datetime.now().isoformat(),
            "server_path": str(server_path),
            "tests": {},
            "issues": [],
            "summary": {}
        }

    async def test_server_startup(self) -> bool:
        """Test that server starts without errors."""
        print("🧪 Testing server startup...")
        try:
            tools = await mcp.list_tools()
            tool_count = len(tools)
            success = tool_count > 0
            self.results["tests"]["server_startup"] = {
                "status": "passed" if success else "failed",
                "tool_count": tool_count,
                "tools": [tool.name for tool in tools]
            }
            print(f"✅ Found {tool_count} tools")
            return success
        except Exception as e:
            self.results["tests"]["server_startup"] = {"status": "error", "error": str(e)}
            print(f"❌ Server startup failed: {e}")
            return False

    async def test_sync_tool(
        self, tool_name: str, params: dict, expected_error_type: Optional[str] = None
    ) -> bool:
        """Test a synchronous tool."""
        print(f"🧪 Testing sync tool: {tool_name}")
        try:
            # Call tool using the MCP server directly
            start_time = time.time()
            result = await mcp.call_tool(tool_name, params)
            end_time = time.time()

            duration = end_time - start_time

            result_data = self.extract_result_data(result)

            # Check both the MCP envelope and the tool's business summary.
            if isinstance(result_data, dict):
                summary = result_data.get("summary") or {}
                business_status = summary.get("status")
                if expected_error_type:
                    expected_error = summary.get("error_type") == expected_error_type
                    normal_success = (
                        result_data.get("status") != "error"
                        and business_status == "success"
                    )
                    success = expected_error or normal_success
                    error_msg = None if success else summary.get("error")
                else:
                    success = (
                        result_data.get("status") != "error"
                        and business_status != "error"
                    )
                    error_msg = result_data.get("error") or summary.get("error")
            else:
                success = False
                error_msg = f"Unexpected result type: {type(result_data).__name__}"

            self.results["tests"][f"sync_tool_{tool_name}"] = {
                "status": "passed" if success else "failed",
                "duration_seconds": round(duration, 2),
                "result_type": str(type(result_data)),
                "error": error_msg if not success else None
            }

            if success:
                if expected_error_type and expected_error:
                    print(f"✅ {tool_name} returned expected {expected_error_type}")
                else:
                    print(f"✅ {tool_name} completed in {duration:.2f}s")
            else:
                print(f"❌ {tool_name} failed: {error_msg or 'Unknown error'}")

            return success
        except Exception as e:
            self.results["tests"][f"sync_tool_{tool_name}"] = {"status": "error", "error": str(e)}
            print(f"❌ {tool_name} error: {e}")
            return False

    def extract_result_data(self, result):
        """Extract data from ToolResult object."""
        if hasattr(result, 'content') and result.content:
            # FastMCP returns a list of TextContent objects
            if isinstance(result.content, list) and len(result.content) > 0:
                first_content = result.content[0]
                if hasattr(first_content, 'text'):
                    try:
                        # Try to parse as JSON
                        import json
                        return json.loads(first_content.text)
                    except json.JSONDecodeError:
                        # If not JSON, return as text
                        return first_content.text
                return first_content
            return result.content
        return result

    async def test_submit_workflow(self, tool_name: str, params: dict) -> bool:
        """Test submit → status → result workflow."""
        print(f"🧪 Testing submit workflow: {tool_name}")
        try:
            # 1. Submit job
            start_time = time.time()
            submit_result_raw = await mcp.call_tool(tool_name, params)
            submit_result = self.extract_result_data(submit_result_raw)

            if not isinstance(submit_result, dict):
                print(f"❌ Submit result not a dict: {type(submit_result)}")
                return False

            if submit_result.get("status") == "error":
                print(f"❌ Submit failed: {submit_result.get('error')}")
                return False

            job_id = submit_result.get("job_id")
            if not job_id:
                print(f"❌ No job_id returned")
                return False

            print(f"📝 Job submitted: {job_id}")

            # 2. Check status
            status_checks = 0
            max_checks = 45  # Allow external download fallbacks up to ~90 seconds
            job_status = "pending"

            while status_checks < max_checks:
                await asyncio.sleep(2)
                status_result_raw = await mcp.call_tool("get_job_status", {"job_id": job_id})
                status_result = self.extract_result_data(status_result_raw)

                if isinstance(status_result, dict) and status_result.get("status") == "error":
                    print(f"❌ Status check failed: {status_result.get('error')}")
                    break

                if isinstance(status_result, dict):
                    job_status = status_result.get("status", "unknown")
                    print(f"📊 Job status: {job_status}")

                    if job_status in ["completed", "failed", "cancelled"]:
                        break

                status_checks += 1

            if job_status in {"pending", "running"}:
                await mcp.call_tool("cancel_job", {"job_id": job_id})
                job_status = "cancelled"

            # 3. Test additional job management tools
            result_available = False
            logs_available = False

            try:
                result_raw = await mcp.call_tool("get_job_result", {"job_id": job_id})
                result = self.extract_result_data(result_raw)
                result_available = isinstance(result, dict) and result.get("status") != "error"
            except:
                pass

            try:
                logs_raw = await mcp.call_tool("get_job_log", {"job_id": job_id, "tail": 10})
                logs = self.extract_result_data(logs_raw)
                logs_available = isinstance(logs, dict) and logs.get("status") != "error"
            except:
                pass

            end_time = time.time()
            duration = end_time - start_time

            success = job_status == "completed" and result_available

            self.results["tests"][f"submit_workflow_{tool_name}"] = {
                "status": "passed" if success else "failed",
                "job_id": job_id,
                "final_status": job_status,
                "duration_seconds": round(duration, 2),
                "status_checks": status_checks,
                "result_available": result_available,
                "logs_available": logs_available
            }

            if success:
                print(f"✅ Submit workflow completed in {duration:.2f}s")
            else:
                print(f"❌ Submit workflow incomplete")

            return success

        except Exception as e:
            self.results["tests"][f"submit_workflow_{tool_name}"] = {"status": "error", "error": str(e)}
            print(f"❌ Submit workflow error: {e}")
            return False

    async def test_job_management(self) -> bool:
        """Test job management tools."""
        print("🧪 Testing job management...")
        try:
            # Test list_jobs
            jobs_result_raw = await mcp.call_tool("list_jobs", {})
            jobs_result = self.extract_result_data(jobs_result_raw)

            if isinstance(jobs_result, dict):
                jobs_success = jobs_result.get("status") != "error"
                error_msg = jobs_result.get("error")
            else:
                jobs_success = True  # If no error thrown, consider success
                error_msg = None

            self.results["tests"]["job_management"] = {
                "status": "passed" if jobs_success else "failed",
                "list_jobs_works": jobs_success,
                "result_type": str(type(jobs_result)),
                "error": error_msg if not jobs_success else None
            }

            if jobs_success:
                print("✅ Job management tools work")
            else:
                print(f"❌ Job management failed: {error_msg}")

            return jobs_success

        except Exception as e:
            self.results["tests"]["job_management"] = {"status": "error", "error": str(e)}
            print(f"❌ Job management error: {e}")
            return False

    async def run_all_tests(self):
        """Run all integration tests."""
        print("🚀 Starting MCP Integration Tests")
        print("=" * 50)

        # Test 1: Server startup
        await self.test_server_startup()

        # Test 2: Sync tools with safe parameters
        sync_tests = [
            ("search_pubmed", {"query": "COVID-19", "max_papers": 3}, None),
            ("search_arxiv", {"query": "machine learning", "max_papers": 3}, None),
            ("search_biorxiv", {"keywords": "CRISPR", "max_papers": 3}, "no_dump"),
            ("get_citations", {"paper_identifier": "10.1038/nature12373"}, None),
            ("lookup_impact_factor", {"journal_name": "Nature"}, None)
        ]

        for tool_name, params, expected_error_type in sync_tests:
            await self.test_sync_tool(tool_name, params, expected_error_type)

        # Test 3: Submit workflow (use small test case)
        await self.test_submit_workflow("submit_pdf_batch", {
            "doi_list": ["10.1371/journal.pone.0000308"],
            "job_name": "integration_test"
        })

        # Test 4: Job management
        await self.test_job_management()

    def generate_report(self) -> str:
        """Generate test report."""
        total = len(self.results["tests"])
        passed = sum(1 for t in self.results["tests"].values() if t.get("status") == "passed")
        failed = sum(1 for t in self.results["tests"].values() if t.get("status") == "failed")
        errors = sum(1 for t in self.results["tests"].values() if t.get("status") == "error")

        self.results["summary"] = {
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "pass_rate": f"{passed/total*100:.1f}%" if total > 0 else "N/A",
            "ready_for_production": passed == total and total > 0
        }

        # Generate markdown report
        report = f"""# MCP Integration Test Results

## Test Information
- **Test Date**: {self.results['test_date']}
- **Server Path**: `{self.results['server_path']}`

## Summary

| Metric | Value |
|--------|-------|
| Total Tests | {total} |
| Passed | {passed} |
| Failed | {failed} |
| Errors | {errors} |
| Pass Rate | {self.results['summary']['pass_rate']} |
| Ready for Production | {'✅ Yes' if self.results['summary']['ready_for_production'] else '❌ No'} |

## Detailed Results

"""

        for test_name, test_result in self.results["tests"].items():
            status = test_result.get("status", "unknown")
            status_icon = "✅" if status == "passed" else "❌" if status == "failed" else "⚠️"

            report += f"### {test_name}\n"
            report += f"- **Status**: {status_icon} {status.title()}\n"

            if "duration_seconds" in test_result:
                report += f"- **Duration**: {test_result['duration_seconds']}s\n"

            if "error" in test_result and test_result["error"]:
                report += f"- **Error**: {test_result['error']}\n"

            report += "\n"

        return report


async def main():
    """Main test runner."""
    runner = MCPTestRunner("src/server.py")

    try:
        await runner.run_all_tests()

        # Generate reports
        report = runner.generate_report()

        # Save detailed JSON results
        results_file = Path("tests/integration_results.json")
        results_file.parent.mkdir(exist_ok=True)

        with open(results_file, "w") as f:
            json.dump(runner.results, f, indent=2)

        # Save markdown report
        report_file = Path("reports/step7_integration.md")
        report_file.parent.mkdir(exist_ok=True)

        with open(report_file, "w") as f:
            f.write(report)

        print("\n" + "=" * 50)
        print("📊 TEST SUMMARY")
        print("=" * 50)
        print(f"Total Tests: {runner.results['summary']['total_tests']}")
        print(f"Passed: {runner.results['summary']['passed']}")
        print(f"Failed: {runner.results['summary']['failed']}")
        print(f"Errors: {runner.results['summary']['errors']}")
        print(f"Pass Rate: {runner.results['summary']['pass_rate']}")
        print(f"Ready for Production: {'✅ Yes' if runner.results['summary']['ready_for_production'] else '❌ No'}")
        print()
        print(f"📝 Reports saved:")
        print(f"  - Detailed JSON: {results_file}")
        print(f"  - Markdown Report: {report_file}")

    except Exception as e:
        print(f"❌ Test runner failed: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
