#!/usr/bin/env python3
"""
Script: arxiv_search.py
Description: Search arXiv for preprints and research papers with keyword-based queries

Original Use Case: examples/use_case_2_arxiv_search.py
Dependencies Removed: loguru (replaced with standard logging), simplified keyword handling

Usage:
    python scripts/arxiv_search.py --input <query_string> --output <output_file>

Example:
    python scripts/arxiv_search.py --input "machine learning biology" --output results/arxiv_results.jsonl
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import logging
import sys
from pathlib import Path
from typing import List, Optional, Dict, Any, Union

import arxiv

# Essential paperscraper imports (required for functionality)
from paperscraper.arxiv import get_and_dump_arxiv_papers, get_arxiv_papers_api
from paperscraper.arxiv.utils import get_query_from_keywords
from paperscraper.utils import dump_papers
from lib.config import normalize_script_config

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "max_papers": 50,
    "backend": "api",
    "sort_by": "relevance",
    "output_format": "jsonl"
}

ARXIV_SORT_OPTIONS = {
    "relevance": arxiv.SortCriterion.Relevance,
    "lastUpdatedDate": arxiv.SortCriterion.LastUpdatedDate,
    "submittedDate": arxiv.SortCriterion.SubmittedDate,
}

# ==============================================================================
# Setup Logging (simplified from loguru)
# ==============================================================================
def setup_logging(verbose: bool = False) -> None:
    """Setup standard logging to replace loguru dependency."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s | %(levelname)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

# ==============================================================================
# Inlined Utility Functions (simplified from repo)
# ==============================================================================
def load_keywords_from_file(filepath: Path) -> List[List[str]]:
    """Load keyword groups from JSON file. Inlined from examples."""
    with open(filepath, 'r') as f:
        keywords = json.load(f)

    if not isinstance(keywords, list):
        raise ValueError("Keywords file must contain a list of keyword groups")

    return keywords

def save_results_summary(output_file: Path) -> Dict[str, Any]:
    """Generate summary of saved results."""
    if not output_file.exists():
        return {"status": "error", "message": "Output file not found"}

    with open(output_file, 'r') as f:
        lines = f.readlines()

    summary = {
        "status": "success",
        "total_papers": len(lines),
        "output_file": str(output_file)
    }

    if lines:
        try:
            first_paper = json.loads(lines[0])
            summary["sample_title"] = first_paper.get('title', 'No title')
            summary["sample_authors"] = first_paper.get('authors', [])
            summary["sample_category"] = first_paper.get('categories', 'No category')
        except json.JSONDecodeError:
            pass

    return summary

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_arxiv_search(
    query: Union[str, List[List[str]]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for arXiv preprint search.

    Args:
        query: Search query string or nested keyword list
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters (max_papers, category, backend, etc.)

    Returns:
        Dict containing:
            - result: Main search results (if output_file not provided)
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata
            - summary: Results summary

    Example:
        >>> result = run_arxiv_search("machine learning biology", "results.jsonl")
        >>> print(result['summary']['total_papers'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **normalize_script_config(config), **kwargs}

    # Convert string query to keyword format expected by paperscraper
    keywords = [[query]] if isinstance(query, str) else query

    category = config.get('category')
    categories = []
    if category:
        categories = [item.strip() for item in category.split(',') if item.strip()]

    # Prepare search parameters
    search_params = {
        'keywords': keywords,
        'max_results': config.get('max_papers', 50),
        'backend': config.get('backend', 'api')
    }

    if config.get('start_date'):
        search_params['start_date'] = config['start_date']

    if config.get('end_date'):
        search_params['end_date'] = config['end_date']

    search_options = {}
    sort_by = config.get('sort_by', 'relevance')
    if sort_by != "relevance" and config.get('backend', 'api') == "api":
        try:
            search_options['sort_by'] = ARXIV_SORT_OPTIONS[sort_by]
        except KeyError as exc:
            raise ValueError(f"Unsupported arXiv sort order: {sort_by}") from exc

    try:
        def fetch_api_papers():
            query_text = get_query_from_keywords(
                keywords,
                start_date=config.get('start_date', 'None'),
                end_date=config.get('end_date', 'None'),
            )
            if categories:
                category_query = " OR ".join(f"cat:{item}" for item in categories)
                query_text = f"{query_text} AND ({category_query})"

            api_options = {'max_results': config.get('max_papers', 50)}
            if search_options:
                api_options['search_options'] = search_options
            return get_arxiv_papers_api(query_text, **api_options)

        if output_file:
            # Save to file
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            if config.get('backend', 'api') == "api":
                papers = fetch_api_papers()
                dump_papers(papers, str(output_path))
            else:
                search_params['output_filepath'] = str(output_path)
                get_and_dump_arxiv_papers(**search_params)

            # Generate summary
            summary = save_results_summary(output_path)

            return {
                "result": None,
                "output_file": str(output_path),
                "metadata": {
                    "query": query,
                    "keywords": keywords,
                    "config": config
                },
                "summary": summary
            }
        else:
            if config.get('backend', 'api') == "api":
                papers = fetch_api_papers()
                result = papers.to_dict('records') if hasattr(papers, 'to_dict') else papers
            else:
                # Local dump search is file-backed by design.
                temp_output = Path("temp_arxiv_results.jsonl")
                search_params['output_filepath'] = str(temp_output)
                get_and_dump_arxiv_papers(**search_params)

                result = []
                if temp_output.exists():
                    with open(temp_output, 'r') as f:
                        for line in f:
                            result.append(json.loads(line.strip()))
                    temp_output.unlink()

            return {
                "result": result,
                "output_file": None,
                "metadata": {
                    "query": query,
                    "keywords": keywords,
                    "config": config
                },
                "summary": {
                    "status": "success",
                    "total_papers": len(result)
                }
            }

    except Exception as e:
        logging.error(f"Error during arXiv search: {e}")
        # Clean up temp file if it exists
        temp_output = Path("temp_arxiv_results.jsonl")
        if temp_output.exists():
            temp_output.unlink()

        return {
            "result": None,
            "output_file": None,
            "metadata": {
                "query": query,
                "config": config
            },
            "summary": {
                "status": "error",
                "error": str(e)
            }
        }

# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--input', '-i', required=True,
                       help='Query string or path to keywords JSON file')
    parser.add_argument('--output', '-o',
                       help='Output file path (JSONL format)')
    parser.add_argument('--config', '-c',
                       help='Config file (JSON)')
    parser.add_argument('--max-papers', '-n', type=int, default=50,
                       help='Maximum number of papers to retrieve')
    parser.add_argument('--category',
                       help='arXiv category (e.g., cs.AI, q-bio, stat.ML)')
    parser.add_argument('--start-date',
                       help='Start date for search (YYYY-MM-DD)')
    parser.add_argument('--end-date',
                       help='End date for search (YYYY-MM-DD)')
    parser.add_argument('--sort-by',
                       choices=["relevance", "lastUpdatedDate", "submittedDate"],
                       default="relevance",
                       help='Sort results by')
    parser.add_argument('--backend',
                       choices=["api", "local"],
                       default="api",
                       help='Backend: api for online search, local for dump search')
    parser.add_argument('--preview', action='store_true',
                       help='Preview results without saving')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose logging')

    args = parser.parse_args()

    # Setup logging
    setup_logging(args.verbose)

    # Load config if provided
    config = None
    if args.config:
        with open(args.config) as f:
            config = json.load(f)

    # Determine if input is a file or query string
    input_path = Path(args.input)
    if input_path.exists() and input_path.suffix == '.json':
        # Load keywords from file
        keywords = load_keywords_from_file(input_path)
        query = keywords
        logging.info(f"Loaded {len(keywords)} keyword groups from {args.input}")
    else:
        # Treat as query string
        query = args.input
        logging.info(f"Using query string: {args.input}")

    # Override config with CLI args
    cli_config = {}
    if args.max_papers != 50:
        cli_config['max_papers'] = args.max_papers
    if args.category:
        cli_config['category'] = args.category
    if args.start_date:
        cli_config['start_date'] = args.start_date
    if args.end_date:
        cli_config['end_date'] = args.end_date
    if args.sort_by != "relevance":
        cli_config['sort_by'] = args.sort_by
    if args.backend != "api":
        cli_config['backend'] = args.backend

    # Merge configs
    final_config = {**(config or {}), **cli_config}

    # Run search
    output_file = None if args.preview else args.output
    result = run_arxiv_search(
        query=query,
        output_file=output_file,
        config=final_config
    )

    # Display results
    if result['summary']['status'] == 'success':
        logging.info(f"✅ Success: Found {result['summary']['total_papers']} papers")
        if args.preview and result['result']:
            print(f"\nPreview of first 3 results:")
            for i, paper in enumerate(result['result'][:3], 1):
                print(f"{i}. {paper.get('title', 'No title')}")
                print(f"   Authors: {', '.join(paper.get('authors', [])[:3])}")
                print(f"   Category: {paper.get('categories', 'Unknown')}")
                print()
        elif result.get('output_file'):
            logging.info(f"Results saved to: {result['output_file']}")
    else:
        logging.error(f"❌ Error: {result['summary'].get('error', 'Unknown error')}")
        if "dump" in str(result['summary'].get('error', '')).lower():
            logging.info("💡 Tip: If using local backend, you may need to download arXiv dump first")
        return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())
