#!/usr/bin/env python3
"""
Script: biorxiv_search.py
Description: Search bioRxiv, medRxiv, and chemRxiv preprint servers using keyword queries

Original Use Case: examples/use_case_3_biorxiv_search.py
Dependencies Removed: loguru (replaced with standard logging), simplified dump handling

Usage:
    python scripts/biorxiv_search.py --input <keywords> --server <server> --output <output_file>

Example:
    python scripts/biorxiv_search.py --input "CRISPR gene editing" --server biorxiv --output results.jsonl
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

from lib.config import normalize_script_config

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "server": "biorxiv",
    "max_papers": 50,
    "output_format": "jsonl",
    "download_dumps_if_missing": False
}

# Available servers
SUPPORTED_SERVERS = ["biorxiv", "medrxiv", "chemrxiv"]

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
def download_server_dumps(servers: List[str]) -> Dict[str, str]:
    """
    Download dumps for specified servers.
    Simplified from original examples/use_case_3_biorxiv_search.py
    """
    from paperscraper.get_dumps import biorxiv, medrxiv, chemrxiv

    dump_functions = {
        'biorxiv': biorxiv,
        'medrxiv': medrxiv,
        'chemrxiv': chemrxiv
    }

    results = {}
    for server in servers:
        if server in dump_functions:
            logging.info(f"Downloading {server} dump... This may take a while.")
            try:
                dump_functions[server]()
                results[server] = "success"
                logging.info(f"{server} dump downloaded successfully!")
            except Exception as e:
                results[server] = f"error: {str(e)}"
                logging.error(f"Failed to download {server} dump: {e}")
        else:
            results[server] = f"error: unknown server"
            logging.error(f"Unknown server: {server}")

    return results

def search_preprints(
    server: str,
    keywords: List[List[str]],
    output_filepath: str,
    max_papers: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Search preprints on specified server.
    Simplified from original examples/use_case_3_biorxiv_search.py
    """
    result = {
        "status": "success",
        "server": server,
        "output_file": output_filepath,
        "papers_count": 0
    }

    try:
        from paperscraper.load_dumps import QUERY_FN_DICT

        if server not in QUERY_FN_DICT:
            result["status"] = "error"
            result["error_type"] = "no_dump"
            result["error"] = (
                f"No dump found for {server}. Run "
                f"'python scripts/biorxiv_search.py --download-dumps --server {server}' first."
            )
            logging.error(result["error"])
            return result

        QUERY_FN_DICT[server](keywords, output_filepath=output_filepath)

        # Count papers in output file
        if Path(output_filepath).exists():
            with open(output_filepath, 'r') as f:
                lines = [line for line in f if line.strip()]
            if max_papers is not None and len(lines) > max_papers:
                lines = lines[:max_papers]
                with open(output_filepath, 'w') as f:
                    f.writelines(lines)
            result["papers_count"] = len(lines)

    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)

        if "No dump found" in str(e):
            result["error_type"] = "no_dump"
            logging.error(f"No dump found for {server}. Please download dumps first.")
        else:
            result["error_type"] = "search_error"
            logging.error(f"Search error: {e}")

    return result

def load_keywords_from_file(filepath: Path) -> List[List[str]]:
    """Load keyword groups from JSON file. Inlined from examples."""
    with open(filepath, 'r') as f:
        keywords = json.load(f)

    if not isinstance(keywords, list):
        raise ValueError("Keywords file must contain a list of keyword groups")

    return keywords

def create_sample_keywords(server: str) -> List[List[str]]:
    """Create sample keywords based on server type. Inlined from examples."""
    if server == 'biorxiv':
        return [
            ["CRISPR", "gene editing", "genome editing"],
            ["protein", "structure", "folding"],
            ["machine learning", "artificial intelligence"]
        ]
    elif server == 'medrxiv':
        return [
            ["COVID-19", "SARS-CoV-2", "pandemic"],
            ["vaccine", "immunization", "vaccination"],
            ["clinical trial", "treatment", "therapy"]
        ]
    elif server == 'chemrxiv':
        return [
            ["drug discovery", "pharmaceutical", "medicinal chemistry"],
            ["organic synthesis", "catalysis"],
            ["computational chemistry", "molecular dynamics"]
        ]
    else:
        return [
            ["research", "study", "analysis"],
            ["data", "method", "approach"]
        ]

def save_results_summary(output_file: Path, server: str) -> Dict[str, Any]:
    """Generate summary of saved results."""
    if not output_file.exists():
        return {"status": "error", "message": "Output file not found"}

    with open(output_file, 'r') as f:
        lines = [line for line in f if line.strip()]

    summary = {
        "status": "success",
        "total_papers": len(lines),
        "server": server,
        "output_file": str(output_file)
    }

    if lines:
        try:
            first_paper = json.loads(lines[0])
            summary["sample_title"] = first_paper.get('title', 'No title')
            summary["sample_authors"] = first_paper.get('authors', 'No authors')
            summary["sample_doi"] = first_paper.get('doi', 'No DOI')
            summary["sample_date"] = first_paper.get('date', 'No date')
        except json.JSONDecodeError:
            pass

    return summary

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_biorxiv_search(
    keywords: Union[str, List[List[str]]],
    server: str = "biorxiv",
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for bioRxiv/medRxiv/chemRxiv preprint search.

    Args:
        keywords: Search keywords (string or nested keyword list)
        server: Preprint server to search (biorxiv, medrxiv, chemrxiv)
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Search results summary
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata
            - summary: Search summary

    Example:
        >>> result = run_biorxiv_search("CRISPR gene editing", "biorxiv", "results.jsonl")
        >>> print(result['summary']['total_papers'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **normalize_script_config(config), **kwargs}
    server = server or config.get('server', 'biorxiv')

    # Validate server
    if server not in SUPPORTED_SERVERS:
        return {
            "result": None,
            "output_file": None,
            "metadata": {"keywords": keywords, "server": server, "config": config},
            "summary": {
                "status": "error",
                "error": f"Unsupported server: {server}. Must be one of: {SUPPORTED_SERVERS}"
            }
        }

    # Convert string keywords to nested list format
    if isinstance(keywords, str):
        keyword_list = [[keywords]]
    else:
        keyword_list = keywords

    try:
        # Set output file
        if not output_file:
            output_file = f"{server}_results.jsonl"
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Perform search
        search_result = search_preprints(
            server,
            keyword_list,
            str(output_path),
            max_papers=config.get('max_papers'),
        )

        if search_result["status"] == "error":
            # Handle missing dumps
            if search_result.get("error_type") == "no_dump" and config.get("download_dumps_if_missing"):
                logging.info(f"Attempting to download {server} dumps...")
                dump_result = download_server_dumps([server])

                if dump_result.get(server) == "success":
                    logging.info("Retrying search after dump download...")
                    search_result = search_preprints(
                        server,
                        keyword_list,
                        str(output_path),
                        max_papers=config.get('max_papers'),
                    )
                else:
                    search_result["error"] = f"Failed to download dumps: {dump_result.get(server)}"

        # Generate summary
        if search_result["status"] == "success":
            summary = save_results_summary(output_path, server)
        else:
            summary = {
                "status": "error",
                "error": search_result.get("error", "Unknown error"),
                "error_type": search_result.get("error_type"),
                "server": server
            }

        return {
            "result": search_result,
            "output_file": str(output_path) if search_result["status"] == "success" else None,
            "metadata": {
                "keywords": keywords,
                "keyword_list": keyword_list,
                "server": server,
                "config": config
            },
            "summary": summary
        }

    except Exception as e:
        logging.error(f"Error during {server} search: {e}")
        return {
            "result": None,
            "output_file": None,
            "metadata": {
                "keywords": keywords,
                "server": server,
                "config": config
            },
            "summary": {
                "status": "error",
                "error": str(e),
                "server": server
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
                           help='Keywords string or path to keywords JSON file')
    input_group.add_argument('--sample', action='store_true',
                           help='Use sample keywords for the selected server')
    input_group.add_argument('--download-dumps', action='store_true',
                           help='Download server dumps only (no search)')

    parser.add_argument('--server', '-s',
                       choices=SUPPORTED_SERVERS,
                       default=None,
                       help='Preprint server to search (default: config or biorxiv)')
    parser.add_argument('--max-papers', '-n', type=int, default=None,
                       help='Maximum number of papers to retrieve')
    parser.add_argument('--output', '-o',
                       help='Output file path (JSONL format)')
    parser.add_argument('--config', '-c',
                       help='Config file (JSON)')
    parser.add_argument('--download-if-missing', action=argparse.BooleanOptionalAction,
                       default=None,
                       help='Automatically download dumps if missing')
    parser.add_argument('--preview', action='store_true',
                       help='Preview search parameters without executing')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose logging')

    args = parser.parse_args()

    # Setup logging
    setup_logging(args.verbose)

    # Load config before selecting the effective server.
    config = None
    if args.config:
        with open(args.config) as f:
            config = json.load(f)
    normalized_config = normalize_script_config(config)
    effective_server = args.server or normalized_config.get('server', 'biorxiv')

    # Handle dump downloads only
    if args.download_dumps:
        logging.info(f"Downloading the {effective_server} dump...")
        results = download_server_dumps([effective_server])

        success_count = sum(1 for status in results.values() if status == "success")
        logging.info(f"Download complete: {success_count}/{len(results)} successful")

        for server, status in results.items():
            if status == "success":
                logging.info(f"✅ {server}: OK")
            else:
                logging.error(f"❌ {server}: {status}")

        return 0 if success_count > 0 else 1

    # Determine keywords
    if args.input:
        input_path = Path(args.input)
        if input_path.exists() and input_path.suffix == '.json':
            # Load keywords from file
            keywords = load_keywords_from_file(input_path)
            logging.info(f"Loaded {len(keywords)} keyword groups from {args.input}")
        else:
            # Treat as keyword string
            keywords = args.input
            logging.info(f"Using keywords: {args.input}")
    elif args.sample:
        # Use sample keywords
        keywords = create_sample_keywords(effective_server)
        logging.info(f"Using sample keywords for {effective_server}")

    if args.preview:
        logging.info("Preview mode - showing search parameters:")
        logging.info(f"Server: {effective_server}")
        logging.info(f"Keywords: {keywords}")
        logging.info(f"Output: {args.output or f'{effective_server}_results.jsonl'}")
        logging.info("To execute search, remove --preview flag")
        return 0

    # Override config with CLI args
    cli_config = {}
    if args.max_papers is not None:
        cli_config['max_papers'] = args.max_papers
    if args.download_if_missing is not None:
        cli_config['download_dumps_if_missing'] = args.download_if_missing

    # Merge configs
    final_config = {**normalized_config, **cli_config}

    # Run search
    result = run_biorxiv_search(
        keywords=keywords,
        server=effective_server,
        output_file=args.output,
        config=final_config
    )

    # Display results
    if result['summary']['status'] == 'success':
        logging.info(f"✅ Success: Found {result['summary']['total_papers']} papers from {args.server}")
        if result['summary']['total_papers'] > 0:
            logging.info(f"📄 Sample: {result['summary']['sample_title']}")
            logging.info(f"👥 Authors: {result['summary']['sample_authors']}")
            logging.info(f"🔗 DOI: {result['summary']['sample_doi']}")

        if result.get('output_file'):
            logging.info(f"Results saved to: {result['output_file']}")
    else:
        logging.error(f"❌ Error: {result['summary'].get('error', 'Unknown error')}")
        if "No dump found" in str(result['summary'].get('error', '')):
            logging.info(f"💡 Tip: Run with --download-dumps to download {args.server} dumps first")
        return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())
