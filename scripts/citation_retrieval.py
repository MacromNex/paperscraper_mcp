#!/usr/bin/env python3
"""
Script: citation_retrieval.py
Description: Retrieve citation counts for research papers using DOI or title via Semantic Scholar API

Original Use Case: examples/use_case_4_citation_retrieval.py
Dependencies Removed: loguru (replaced with standard logging), simplified batch processing

Usage:
    python scripts/citation_retrieval.py --input <doi_or_title> --output <output_file>

Example:
    python scripts/citation_retrieval.py --input "10.1038/s42256-023-00639-z" --output results/citations.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import logging
import sys
import time
import requests
from pathlib import Path
from typing import Dict, List, Optional, Any, Union

# Essential paperscraper imports (required for functionality)
from paperscraper.citations import get_citations_by_doi, get_citations_from_title
from lib.config import normalize_script_config
from semanticscholar import SemanticScholar

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "rate_limit_delay": 1.0,  # Delay between requests in seconds
    "output_format": "json"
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
def is_doi(identifier: str) -> bool:
    """Check if identifier looks like a DOI."""
    return identifier.startswith('10.') and '/' in identifier


def get_citations_from_title_openalex(title: str) -> int:
    """Resolve citation count from the OpenAlex title search API."""
    response = requests.get(
        "https://api.openalex.org/works",
        params={"search": title, "per-page": 1},
        timeout=15,
    )
    response.raise_for_status()
    results = response.json().get("results") or []
    if not results:
        raise ValueError("OpenAlex returned no matches")
    return int(results[0].get("cited_by_count", 0))


def get_citations_from_title_with_fallback(title: str) -> int:
    """Resolve a title through OpenAlex, Semantic Scholar, then Google Scholar."""
    try:
        return get_citations_from_title_openalex(title)
    except Exception as openalex_error:
        try:
            matches = SemanticScholar().search_paper(
                title, limit=1, fields=["title", "citationCount"]
            )
            if not matches:
                raise ValueError("Semantic Scholar returned no matches")
            return int(matches[0].citationCount)
        except Exception as semantic_error:
            try:
                return get_citations_from_title(title)
            except Exception as scholar_error:
                raise RuntimeError(
                    "Could not retrieve citations by title. "
                    f"OpenAlex: {openalex_error}; "
                    f"Semantic Scholar: {semantic_error}; "
                    f"Google Scholar: {scholar_error}"
                ) from scholar_error

def process_single_paper(identifier: str, identifier_type: str = None) -> Dict[str, Any]:
    """
    Process a single paper and get citation count.
    Simplified from original examples/use_case_4_citation_retrieval.py
    """
    # Auto-detect identifier type if not specified
    if identifier_type is None:
        identifier_type = 'doi' if is_doi(identifier) else 'title'

    result = {
        'identifier': identifier,
        'identifier_type': identifier_type,
        'citations': 0,
        'status': 'success'
    }

    try:
        if identifier_type == 'doi':
            citations = get_citations_by_doi(identifier)
        elif identifier_type == 'title':
            citations = get_citations_from_title_with_fallback(identifier)
        else:
            raise ValueError(f"Invalid identifier type: {identifier_type}")

        result['citations'] = citations
        logging.info(f"Found {citations} citations for {identifier_type}: {identifier}")

    except Exception as e:
        result['status'] = 'error'
        result['error'] = str(e)
        logging.error(f"Error getting citations for {identifier}: {e}")

    return result

def process_batch_list(
    papers: List[Dict[str, str]],
    delay: float = 1.0
) -> List[Dict[str, Any]]:
    """Process a list of papers and retrieve citations."""
    results = []

    for i, paper in enumerate(papers, 1):
        logging.info(f"Processing paper {i}/{len(papers)}")

        # Determine identifier type and value
        if 'doi' in paper and paper['doi']:
            identifier = paper['doi']
            identifier_type = 'doi'
        elif 'title' in paper and paper['title']:
            identifier = paper['title']
            identifier_type = 'title'
        else:
            logging.error(f"Paper {i} has no valid DOI or title")
            continue

        # Get citations
        result = process_single_paper(identifier, identifier_type)

        # Add original paper data
        result.update(paper)
        results.append(result)

        # Rate limiting (don't wait after the last request)
        if i < len(papers):
            time.sleep(delay)

    return results

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_citation_retrieval(
    input_data: Union[str, List[Dict[str, str]]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for citation count retrieval.

    Args:
        input_data: DOI/title string or list of paper dicts with 'doi'/'title' keys
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters (rate_limit_delay, etc.)

    Returns:
        Dict containing:
            - result: Citation results
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata
            - summary: Results summary

    Example:
        >>> result = run_citation_retrieval("10.1038/s42256-023-00639-z")
        >>> print(result['summary']['total_citations'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **normalize_script_config(config), **kwargs}

    try:
        if isinstance(input_data, str):
            # Single paper processing
            result = process_single_paper(input_data)
            results_list = [result]
        else:
            # Batch processing
            results_list = process_batch_list(
                input_data,
                delay=config.get('rate_limit_delay', 1.0)
            )

        # Generate summary statistics
        successful = [r for r in results_list if r['status'] == 'success']
        failed = [r for r in results_list if r['status'] == 'error']

        summary = {
            "status": "success" if successful else "error",
            "total_papers": len(results_list),
            "successful": len(successful),
            "failed": len(failed)
        }

        if successful:
            total_citations = sum(r['citations'] for r in successful)
            summary.update({
                "total_citations": total_citations,
                "average_citations": round(total_citations / len(successful), 1) if successful else 0,
                "max_citations": max(r['citations'] for r in successful),
                "min_citations": min(r['citations'] for r in successful)
            })

        # Save to file if requested
        output_path = None
        if output_file:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Save results
            if len(results_list) == 1:
                # Single result as JSON object
                with open(output_path, 'w') as f:
                    json.dump(results_list[0], f, indent=2)
            else:
                # Multiple results as JSON array or JSONL
                if output_path.suffix == '.jsonl':
                    with open(output_path, 'w') as f:
                        for result in results_list:
                            f.write(json.dumps(result) + '\n')
                else:
                    with open(output_path, 'w') as f:
                        json.dump(results_list, f, indent=2)

        return {
            "result": results_list[0] if len(results_list) == 1 else results_list,
            "output_file": str(output_path) if output_path else None,
            "metadata": {
                "input_data": input_data,
                "config": config
            },
            "summary": summary
        }

    except Exception as e:
        logging.error(f"Error during citation retrieval: {e}")
        return {
            "result": None,
            "output_file": None,
            "metadata": {
                "input_data": input_data,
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

    # Input options
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--input', '-i',
                           help='DOI, paper title, or path to JSON file with papers')
    input_group.add_argument('--doi',
                           help='DOI of the paper')
    input_group.add_argument('--title',
                           help='Title of the paper')

    parser.add_argument('--output', '-o',
                       help='Output file path (JSON or JSONL)')
    parser.add_argument('--config', '-c',
                       help='Config file (JSON)')
    parser.add_argument('--delay', type=float, default=1.0,
                       help='Delay between requests in seconds (for batch processing)')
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

    # Determine input data
    if args.input:
        input_path = Path(args.input)
        if input_path.exists() and input_path.suffix == '.json':
            # Load papers from JSON file
            with open(input_path) as f:
                input_data = json.load(f)
                if not isinstance(input_data, list):
                    input_data = [input_data]
            logging.info(f"Loaded {len(input_data)} papers from {args.input}")
        elif input_path.exists() and input_path.suffix == '.jsonl':
            # Load papers from JSONL file
            input_data = []
            with open(input_path) as f:
                for line in f:
                    input_data.append(json.loads(line.strip()))
            logging.info(f"Loaded {len(input_data)} papers from {args.input}")
        else:
            # Treat as identifier string
            input_data = args.input
            logging.info(f"Using identifier: {args.input}")
    elif args.doi:
        input_data = args.doi
        logging.info(f"Using DOI: {args.doi}")
    elif args.title:
        input_data = args.title
        logging.info(f"Using title: {args.title}")

    # Override config with CLI args
    cli_config = {}
    if args.delay != 1.0:
        cli_config['rate_limit_delay'] = args.delay

    # Merge configs
    final_config = {**(config or {}), **cli_config}

    # Run citation retrieval
    result = run_citation_retrieval(
        input_data=input_data,
        output_file=args.output,
        config=final_config
    )

    # Display results
    if result['summary']['status'] == 'success':
        if isinstance(result['result'], list):
            # Batch results
            logging.info(f"✅ Success: Processed {result['summary']['total_papers']} papers")
            logging.info(f"📊 Total citations: {result['summary']['total_citations']}")
            logging.info(f"📈 Average: {result['summary']['average_citations']} citations/paper")

            # Show top papers
            successful_results = [r for r in result['result'] if r['status'] == 'success']
            if successful_results:
                top_papers = sorted(successful_results, key=lambda x: x['citations'], reverse=True)[:3]
                print("\nTop 3 most cited papers:")
                for i, paper in enumerate(top_papers, 1):
                    title = paper.get('title', paper.get('doi', paper['identifier']))
                    print(f"{i}. {title[:80]}... ({paper['citations']} citations)")
        else:
            # Single result
            citations = result['result']['citations']
            identifier = result['result']['identifier']
            logging.info(f"✅ Success: Found {citations} citations for: {identifier}")

        if result.get('output_file'):
            logging.info(f"Results saved to: {result['output_file']}")
    else:
        logging.error(f"❌ Error: {result['summary'].get('error', 'Unknown error')}")
        return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())
