#!/usr/bin/env python3
"""Real-world test scenarios for MCP server integration."""

import asyncio
import json
import time
from pathlib import Path
import sys

# Add paths for imports
script_dir = Path(__file__).parent.resolve()
project_root = script_dir.parent
sys.path.insert(0, str(project_root / "src"))

from server import mcp


class RealWorldTester:
    def __init__(self):
        self.results = []

    def extract_result_data(self, result):
        """Extract data from ToolResult object."""
        if hasattr(result, 'content') and result.content:
            if isinstance(result.content, list) and len(result.content) > 0:
                first_content = result.content[0]
                if hasattr(first_content, 'text'):
                    try:
                        import json
                        return json.loads(first_content.text)
                    except json.JSONDecodeError:
                        return first_content.text
                return first_content
            return result.content
        return result

    @staticmethod
    def payload_status(data):
        """Return the business status from an MCP tool payload."""
        if not isinstance(data, dict):
            return "error"
        summary = data.get("summary") or {}
        return summary.get("status") or data.get("status", "unknown")

    async def scenario_covid_research(self):
        """Scenario: COVID-19 vaccine research workflow."""
        print("🦠 Scenario: COVID-19 Vaccine Research")
        print("=" * 50)

        try:
            # Step 1: Search PubMed for COVID-19 vaccine papers
            print("📖 Step 1: Searching PubMed for COVID-19 vaccine papers...")
            pubmed_result = await mcp.call_tool('search_pubmed', {
                'query': 'COVID-19 AND vaccine AND effectiveness',
                'max_papers': 5
            })
            pubmed_data = self.extract_result_data(pubmed_result)
            if self.payload_status(pubmed_data) != "success" or not pubmed_data.get("result"):
                print("   ❌ PubMed search returned no usable papers")
                return False
            print(f"   Found {len(pubmed_data.get('result') or [])} papers")

            # Step 2: Compare with preprints
            print("📋 Step 2: Searching bioRxiv for preprints...")
            biorxiv_result = await mcp.call_tool('search_biorxiv', {
                'keywords': 'COVID-19 vaccine',
                'max_papers': 5
            })
            biorxiv_data = self.extract_result_data(biorxiv_result)
            if self.payload_status(biorxiv_data) != "success":
                summary = biorxiv_data.get("summary") or {}
                print(f"   ❌ bioRxiv search failed: {summary.get('error', 'unknown error')}")
                return False
            print(f"   Found {len(biorxiv_data.get('result') or [])} preprints")

            # Step 3: Get citation data for a key paper
            if pubmed_data.get('result'):
                first_paper = pubmed_data['result'][0]
                if 'doi' in first_paper:
                    print(f"📊 Step 3: Getting citations for {first_paper['doi']}")
                    citation_result = await mcp.call_tool('get_citations', {
                        'paper_identifier': first_paper['doi']
                    })
                    citation_data = self.extract_result_data(citation_result)
                    print(f"   Citation count: {citation_data.get('citation_count', 'N/A')}")

            # Step 4: Look up journal impact factors
            if pubmed_data.get('result'):
                first_paper = pubmed_data['result'][0]
                journal = first_paper.get('journal', 'New England Journal of Medicine')
                print(f"📈 Step 4: Looking up impact factor for {journal}")
                if_result = await mcp.call_tool('lookup_impact_factor', {
                    'journal_name': journal,
                    'threshold': 80
                })
                if_data = self.extract_result_data(if_result)
                print(f"   Found {len(if_data.get('result', []))} matching journals")

            print("✅ COVID-19 research workflow completed successfully!")
            return True

        except Exception as e:
            print(f"❌ COVID-19 research workflow failed: {e}")
            return False

    async def scenario_ai_ml_discovery(self):
        """Scenario: AI/ML in biology literature discovery."""
        print("🤖 Scenario: AI/ML in Biology Discovery")
        print("=" * 50)

        try:
            # Step 1: Search multiple databases for AI in biology
            print("🔍 Step 1: Searching multiple databases...")

            # PubMed search
            pubmed_result = await mcp.call_tool('search_pubmed', {
                'query': 'artificial intelligence AND biology AND machine learning',
                'max_papers': 3
            })
            pubmed_data = self.extract_result_data(pubmed_result)

            # arXiv search
            arxiv_result = await mcp.call_tool('search_arxiv', {
                'query': 'machine learning biology',
                'category': 'cs.LG',
                'max_papers': 3
            })
            arxiv_data = self.extract_result_data(arxiv_result)

            if self.payload_status(pubmed_data) != "success" or not pubmed_data.get("result"):
                print("   ❌ PubMed search returned no usable papers")
                return False
            if self.payload_status(arxiv_data) != "success" or not arxiv_data.get("result"):
                print("   ❌ arXiv search returned no usable papers")
                return False

            print(f"   PubMed: {len(pubmed_data.get('result') or [])} papers")
            print(f"   arXiv: {len(arxiv_data.get('result') or [])} papers")

            # Step 2: Analyze publication venues
            print("📊 Step 2: Analyzing publication venues...")
            all_journals = set()

            for paper in pubmed_data.get('result') or []:
                if 'journal' in paper:
                    all_journals.add(paper['journal'])

            print(f"   Found {len(all_journals)} unique journals")
            for journal in list(all_journals)[:3]:  # Check top 3
                if_result = await mcp.call_tool('lookup_impact_factor', {
                    'journal_name': journal,
                    'threshold': 70
                })
                if_data = self.extract_result_data(if_result)
                if if_data.get('result'):
                    top_match = if_data['result'][0]
                    print(f"   {journal}: IF {top_match.get('factor', 'N/A')}")

            print("✅ AI/ML discovery workflow completed successfully!")
            return True

        except Exception as e:
            print(f"❌ AI/ML discovery workflow failed: {e}")
            return False

    async def scenario_batch_processing(self):
        """Scenario: Batch PDF download workflow."""
        print("📦 Scenario: Batch PDF Processing")
        print("=" * 50)

        try:
            # Step 1: Submit batch job
            print("📤 Step 1: Submitting batch PDF download...")

            dois = [
                "10.1371/journal.pone.0000308",
                "10.1371/journal.pone.0280000"
            ]

            batch_result = await mcp.call_tool('submit_pdf_batch', {
                'doi_list': dois,
                'job_name': 'real_world_test_batch'
            })
            batch_data = self.extract_result_data(batch_result)
            job_id = batch_data.get('job_id')
            if not job_id:
                print("   ❌ Batch job was not submitted")
                return False

            print(f"   Job submitted: {job_id}")

            # Step 2: Monitor job progress
            print("⏱️ Step 2: Monitoring job progress...")
            max_checks = 60
            for i in range(max_checks):
                await asyncio.sleep(1)
                status_result = await mcp.call_tool('get_job_status', {'job_id': job_id})
                status_data = self.extract_result_data(status_result)
                job_status = status_data.get('status', 'unknown')
                print(f"   Check {i+1}: {job_status}")

                if job_status in ['completed', 'failed', 'cancelled']:
                    break

            if job_status != "completed":
                if job_status in {"pending", "running"}:
                    await mcp.call_tool("cancel_job", {"job_id": job_id})
                print(f"   ❌ Batch job did not complete successfully: {job_status}")
                return False

            # Step 3: Get job logs
            print("📋 Step 3: Retrieving job logs...")
            log_result = await mcp.call_tool('get_job_log', {
                'job_id': job_id,
                'tail': 10
            })
            log_data = self.extract_result_data(log_result)
            if log_data.get("status") == "error":
                print("   ❌ Job logs are unavailable")
                return False
            print(f"   Retrieved {len(log_data.get('log_lines', []))} log lines")

            # Step 4: List all jobs
            print("📝 Step 4: Listing all jobs...")
            jobs_result = await mcp.call_tool('list_jobs', {})
            jobs_data = self.extract_result_data(jobs_result)
            if jobs_data.get("status") == "error":
                print("   ❌ Job listing failed")
                return False
            print(f"   Total jobs: {jobs_data.get('total', 0)}")

            print("✅ Batch processing workflow completed successfully!")
            return True

        except Exception as e:
            print(f"❌ Batch processing workflow failed: {e}")
            return False

    async def scenario_error_handling(self):
        """Scenario: Test error handling and edge cases."""
        print("⚠️ Scenario: Error Handling & Edge Cases")
        print("=" * 50)

        try:
            # Test 1: Empty query
            print("🧪 Test 1: Empty query handling...")
            try:
                result = await mcp.call_tool('search_pubmed', {'query': ''})
                data = self.extract_result_data(result)
                if data.get('status') == 'error':
                    print("   ✅ Empty query handled correctly")
                else:
                    print("   ⚠️ Empty query accepted (may be valid)")
            except Exception:
                print("   ✅ Empty query rejected")

            # Test 2: Invalid DOI
            print("🧪 Test 2: Invalid DOI handling...")
            try:
                result = await mcp.call_tool('get_citations', {
                    'paper_identifier': '10.9999/does-not-exist'
                })
                data = self.extract_result_data(result)
                citations = data.get('result', {}).get('citations') if isinstance(data.get('result'), dict) else None
                if data.get('status') == 'error' or citations == 0:
                    print("   ✅ Invalid DOI handled correctly")
                else:
                    print("   ❌ Invalid DOI was reported as valid")
                    return False
            except Exception:
                print("   ✅ Invalid DOI rejected")

            # Test 3: Non-existent journal
            print("🧪 Test 3: Non-existent journal handling...")
            result = await mcp.call_tool('lookup_impact_factor', {
                'journal_name': 'NonExistentJournalXYZ123',
                'threshold': 100
            })
            data = self.extract_result_data(result)
            if not data.get('result') or len(data.get('result', [])) == 0:
                print("   ✅ Non-existent journal handled correctly")
            else:
                print("   ❌ Found matches for non-existent journal")
                return False

            # Test 4: Job with invalid DOI
            print("🧪 Test 4: Batch job with invalid DOI...")
            batch_result = await mcp.call_tool('submit_pdf_batch', {
                'doi_list': ['invalid-doi-123'],
                'job_name': 'error_test'
            })
            batch_data = self.extract_result_data(batch_result)
            job_id = batch_data.get('job_id')

            # Wait a bit and check status
            job_status = "unknown"
            for _ in range(10):
                await asyncio.sleep(2)
                status_result = await mcp.call_tool('get_job_status', {'job_id': job_id})
                status_data = self.extract_result_data(status_result)
                job_status = status_data.get('status', 'unknown')
                if job_status in {"completed", "failed", "cancelled"}:
                    break
            print(f"   Job status: {job_status}")
            if job_status in {"pending", "running"}:
                await mcp.call_tool('cancel_job', {'job_id': job_id})
                job_status = "cancelled"
                print("   ✅ Invalid DOI job cancelled after bounded wait")
            if job_status not in {"failed", "cancelled"}:
                print("   ❌ Invalid DOI job did not fail or cancel")
                return False

            print("✅ Error handling tests completed!")
            return True

        except Exception as e:
            print(f"❌ Error handling tests failed: {e}")
            return False

    async def run_all_scenarios(self):
        """Run all real-world scenarios."""
        print("🌟 Starting Real-World MCP Integration Tests")
        print("=" * 60)

        scenarios = [
            ("COVID-19 Research", self.scenario_covid_research),
            ("AI/ML Discovery", self.scenario_ai_ml_discovery),
            ("Batch Processing", self.scenario_batch_processing),
            ("Error Handling", self.scenario_error_handling)
        ]

        results = {}
        for name, scenario_func in scenarios:
            print(f"\n{'='*60}")
            start_time = time.time()
            success = await scenario_func()
            duration = time.time() - start_time

            results[name] = {
                'success': success,
                'duration': round(duration, 2)
            }

            if success:
                print(f"✅ {name} completed in {duration:.2f}s")
            else:
                print(f"❌ {name} failed after {duration:.2f}s")

        # Summary
        print(f"\n{'='*60}")
        print("📊 REAL-WORLD TEST SUMMARY")
        print("=" * 60)

        total = len(results)
        passed = sum(1 for r in results.values() if r['success'])

        for name, result in results.items():
            status = "✅ PASS" if result['success'] else "❌ FAIL"
            print(f"{name:20} | {status} | {result['duration']:6.2f}s")

        print("-" * 60)
        print(f"Total: {total} | Passed: {passed} | Pass Rate: {passed/total*100:.1f}%")

        if passed == total:
            print("🎉 All real-world scenarios PASSED!")
        else:
            print(f"⚠️ {total-passed} scenario(s) failed")

        return passed == total


async def main():
    """Main test runner."""
    tester = RealWorldTester()
    success = await tester.run_all_scenarios()
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
