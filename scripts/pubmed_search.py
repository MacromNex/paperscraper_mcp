#!/usr/bin/env python3
"""
Script: pubmed_search.py
Description: Search PubMed database for academic papers using keyword-based Boolean queries

Original Use Case: examples/use_case_1_pubmed_search.py
Dependencies Removed: loguru (replaced with standard logging), complex keyword logic simplified

Usage:
    python scripts/pubmed_search.py --input <query_string> --output <output_file>

Example:
    python scripts/pubmed_search.py --input "COVID-19 AND machine learning" --output results/pubmed_results.jsonl
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any, Union

# Essential paperscraper imports (required for functionality)
from paperscraper.pubmed import get_and_dump_pubmed_papers, get_pubmed_papers
from lib.config import normalize_script_config

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "max_papers": 50,
    "fields": ["title", "abstract", "authors", "journal", "doi", "date"],
    "output_format": "jsonl"
}


def _normalize_pubmed_date(value: Optional[str]) -> Optional[str]:
    """Normalize a user-facing ISO date to the format accepted by paperscraper."""
    if not value:
        return None

    for date_format in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, date_format).strftime("%Y/%m/%d")
        except ValueError:
            continue

    raise ValueError(f"Invalid date '{value}'; expected YYYY-MM-DD")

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
            summary["sample_authors"] = first_paper.get('authors', [])[:3]  # First 3 authors
        except json.JSONDecodeError:
            pass

    return summary

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_pubmed_search(
    query: Union[str, List[List[str]]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for PubMed literature search.

    Args:
        query: Search query string or nested keyword list
        output_file: Path to save output (optional, returns data if not provided)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters (max_papers, start_date, end_date, etc.)

    Returns:
        Dict containing:
            - result: Main search results (if output_file not provided)
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata
            - summary: Results summary

    Example:
        >>> result = run_pubmed_search("COVID-19 AND machine learning", "results.jsonl")
        >>> print(result['summary']['total_papers'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **normalize_script_config(config), **kwargs}

    # Convert string query to keyword format expected by paperscraper
    if isinstance(query, str):
        keywords = [[query]]
    else:
        keywords = query

    # Prepare search parameters
    search_params = {
        'keywords': keywords,
        'max_results': config.get('max_papers', 50)
    }
    start_date = _normalize_pubmed_date(config.get('start_date'))
    end_date = _normalize_pubmed_date(config.get('end_date'))

    # Add optional date filters
    if start_date:
        search_params['start_date'] = start_date
    if end_date:
        search_params['end_date'] = end_date

    try:
        if output_file:
            # Save to file
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            search_params['output_filepath'] = str(output_path)

            get_and_dump_pubmed_papers(**search_params)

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
            # Return data directly
            query_text = (
                query
                if isinstance(query, str)
                else ' AND '.join([' OR '.join(group) for group in keywords])
            )
            if start_date or end_date:
                start_bound = start_date or "1000/01/01"
                end_bound = end_date or "3000/01/01"
                query_text += (
                    f' AND ("{start_bound}"[Date - Create]'
                    f' : "{end_bound}"[Date - Create])'
                )

            results_df = get_pubmed_papers(
                query_text,
                fields=config.get('fields', DEFAULT_CONFIG['fields']),
                max_results=config.get('max_papers', 50)
            )

            # Convert DataFrame to list of dicts
            result = results_df.to_dict('records') if hasattr(results_df, 'to_dict') else results_df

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
                    "total_papers": len(result) if result else 0
                }
            }

    except Exception as e:
        logging.error(f"Error during PubMed search: {e}")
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
    parser.add_argument('--start-date',
                       help='Start date for search (YYYY-MM-DD)')
    parser.add_argument('--end-date',
                       help='End date for search (YYYY-MM-DD)')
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
    if args.start_date:
        cli_config['start_date'] = args.start_date
    if args.end_date:
        cli_config['end_date'] = args.end_date

    # Merge configs
    final_config = {**(config or {}), **cli_config}

    # Run search
    output_file = None if args.preview else args.output
    result = run_pubmed_search(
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
                print(f"   Journal: {paper.get('journal', 'Unknown')}")
                print()
        elif result.get('output_file'):
            logging.info(f"Results saved to: {result['output_file']}")
    else:
        logging.error(f"❌ Error: {result['summary'].get('error', 'Unknown error')}")
        return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())
