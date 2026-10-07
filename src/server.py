"""MCP Server for paperscraper

Provides both synchronous and asynchronous (submit) APIs for academic paper research tools.
"""

from fastmcp import FastMCP
from pathlib import Path
from typing import Optional, List, Union, Dict, Any
import sys

# Setup paths
SCRIPT_DIR = Path(__file__).parent.resolve()
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

from jobs.manager import job_manager
from loguru import logger

# Create MCP server
mcp = FastMCP("paperscraper")


def _tool_response(result: Dict[str, Any]) -> Dict[str, Any]:
    """Build a top-level MCP response and propagate business errors."""
    response = {"status": "success", **result}
    summary = result.get("summary") if isinstance(result, dict) else None
    summary = summary if isinstance(summary, dict) else {}
    if response.get("status") == "error" or summary.get("status") == "error":
        response["status"] = "error"
        response["error"] = (
            summary.get("error")
            or (result.get("error") if isinstance(result, dict) else None)
            or "Tool execution failed"
        )
    return response

# ==============================================================================
# Job Management Tools (for async operations)
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """
    Get the status of a submitted job.

    Args:
        job_id: The job ID returned from a submit_* function

    Returns:
        Dictionary with job status, timestamps, and any errors
    """
    return job_manager.get_job_status(job_id)

@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """
    Get the results of a completed job.

    Args:
        job_id: The job ID of a completed job

    Returns:
        Dictionary with the job results or error if not completed
    """
    return job_manager.get_job_result(job_id)

@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """
    Get log output from a running or completed job.

    Args:
        job_id: The job ID to get logs for
        tail: Number of lines from end (default: 50, use 0 for all)

    Returns:
        Dictionary with log lines and total line count
    """
    return job_manager.get_job_log(job_id, tail)

@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """
    Cancel a running job.

    Args:
        job_id: The job ID to cancel

    Returns:
        Success or error message
    """
    return job_manager.cancel_job(job_id)

@mcp.tool()
def list_jobs(status: Optional[str] = None) -> dict:
    """
    List all submitted jobs.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        List of jobs with their status
    """
    return job_manager.list_jobs(status)

# ==============================================================================
# Synchronous Tools (for fast operations < 10 min)
# ==============================================================================

@mcp.tool()
def search_pubmed(
    query: str,
    max_papers: int = 50,
    output_file: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
) -> dict:
    """
    Search PubMed database for academic papers using keyword-based Boolean queries.

    Fast operation (typically completes in seconds). Returns results immediately.

    Args:
        query: Search query string (e.g., "COVID-19 AND machine learning")
        max_papers: Maximum number of papers to retrieve (default: 50)
        output_file: Optional path to save results as JSONL
        start_date: Optional start date filter (YYYY-MM-DD format)
        end_date: Optional end date filter (YYYY-MM-DD format)

    Returns:
        Dictionary with search results and metadata
    """
    from pubmed_search import run_pubmed_search

    try:
        result = run_pubmed_search(
            query=query,
            output_file=output_file,
            config={
                'max_papers': max_papers,
                'start_date': start_date,
                'end_date': end_date
            }
        )
        return _tool_response(result)
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"PubMed search failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def search_arxiv(
    query: str,
    max_papers: int = 50,
    category: Optional[str] = None,
    output_file: Optional[str] = None
) -> dict:
    """
    Search arXiv for preprints and research papers with keyword-based queries.

    Fast operation (typically completes in seconds). Returns results immediately.

    Args:
        query: Search query string (e.g., "machine learning")
        max_papers: Maximum number of papers to retrieve (default: 50)
        category: Optional arXiv category filter (e.g., "cs.AI", "cs.LG")
        output_file: Optional path to save results as JSONL

    Returns:
        Dictionary with search results and metadata
    """
    from arxiv_search import run_arxiv_search

    try:
        result = run_arxiv_search(
            query=query,
            output_file=output_file,
            config={
                'max_papers': max_papers,
                'category': category
            }
        )
        return _tool_response(result)
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"arXiv search failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def search_biorxiv(
    keywords: str,
    server: str = "biorxiv",
    max_papers: int = 50,
    output_file: Optional[str] = None
) -> dict:
    """
    Search bioRxiv, medRxiv, and chemRxiv preprint servers using keyword queries.

    Fast operation (typically completes in seconds). Returns results immediately.

    Args:
        keywords: Search keywords (e.g., "CRISPR", "cancer immunotherapy")
        server: Preprint server ("biorxiv", "medrxiv", or "chemrxiv")
        max_papers: Maximum number of papers to retrieve (default: 50)
        output_file: Optional path to save results as JSONL

    Returns:
        Dictionary with search results and metadata
    """
    from biorxiv_search import run_biorxiv_search

    try:
        result = run_biorxiv_search(
            keywords=keywords,
            server=server,
            output_file=output_file,
            config={
                'max_papers': max_papers
            }
        )
        return _tool_response(result)
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"bioRxiv search failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def get_citations(
    paper_identifier: str,
    output_file: Optional[str] = None
) -> dict:
    """
    Retrieve citation counts for research papers using DOI or title via Semantic Scholar API.

    Fast operation (typically completes in 1-2 seconds). Returns results immediately.

    Args:
        paper_identifier: DOI (e.g., "10.1038/s42256-023-00639-z") or paper title
        output_file: Optional path to save citation data as JSON

    Returns:
        Dictionary with citation count and paper metadata
    """
    from citation_retrieval import run_citation_retrieval

    try:
        result = run_citation_retrieval(
            input_data=paper_identifier,
            output_file=output_file
        )
        return _tool_response(result)
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"Citation retrieval failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def lookup_impact_factor(
    journal_name: str,
    threshold: int = 80,
    output_file: Optional[str] = None
) -> dict:
    """
    Search for journal impact factors using fuzzy search and filtering.

    Fast operation (typically completes in seconds). Returns results immediately.

    Args:
        journal_name: Journal name to search for (e.g., "Nature", "Science")
        threshold: Fuzzy search threshold (0-100, default: 80.0)
        output_file: Optional path to save results as JSON

    Returns:
        Dictionary with impact factor data and journal information
    """
    from impact_factor_lookup import run_impact_factor_lookup

    try:
        result = run_impact_factor_lookup(
            input_data=journal_name,
            output_file=output_file,
            config={
                'threshold': threshold
            }
        )
        return _tool_response(result)
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"Impact factor lookup failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def download_single_pdf(
    doi: str,
    output_file: Optional[str] = None,
    api_keys_file: Optional[str] = None
) -> dict:
    """
    Download a single PDF for a research paper using its DOI.

    Fast operation for single PDFs (typically completes in 5-30 seconds).
    For bulk downloads, use submit_pdf_batch instead.

    Args:
        doi: DOI of the paper (e.g., "10.48550/arXiv.2207.03928")
        output_file: Optional path to save PDF
        api_keys_file: Optional path to API keys configuration file

    Returns:
        Dictionary with download result and file paths
    """
    from pdf_download import run_pdf_download

    try:
        result = run_pdf_download(
            input_data=doi,
            output_path=output_file,
            config={
                'api_keys': api_keys_file
            }
        )
        return _tool_response(result)
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"PDF download failed: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Submit Tools (for long-running operations > 10 min)
# ==============================================================================

@mcp.tool()
def submit_pdf_batch(
    doi_list: List[str],
    output_dir: Optional[str] = None,
    api_keys_file: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit batch PDF download for multiple papers for background processing.

    This operation may take more than 10 minutes for large batches due to rate limiting.
    Returns a job_id for tracking progress.

    Args:
        doi_list: List of DOIs to download (e.g., ["10.1038/nature12373", "10.1126/science.1234567"])
        output_dir: Directory to save downloaded PDFs
        api_keys_file: Optional path to API keys configuration file
        job_name: Optional name for the job (for easier tracking)

    Returns:
        Dictionary with job_id for tracking. Use:
        - get_job_status(job_id) to check progress
        - get_job_result(job_id) to get results when completed
        - get_job_log(job_id) to see execution logs
    """
    if not doi_list or len(doi_list) == 0:
        return {"status": "error", "error": "DOI list cannot be empty"}

    script_path = str(SCRIPTS_DIR / "pdf_download.py")

    # Convert list to comma-separated string for CLI
    dois_str = ",".join(doi_list)

    return job_manager.submit_job(
        script_path=script_path,
        args={
            "input": dois_str,
            "output_dir": output_dir or "downloaded_papers",
            "api_keys": api_keys_file
        },
        job_name=job_name or f"pdf_batch_{len(doi_list)}_papers",
        result_file_arg="result_file",
    )

# ==============================================================================
# Entry Point
# ==============================================================================

if __name__ == "__main__":
    mcp.run()
