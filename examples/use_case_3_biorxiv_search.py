#!/usr/bin/env python3
"""
bioRxiv/medRxiv/chemRxiv Preprint Search

This script demonstrates how to search bioRxiv, medRxiv, and chemRxiv preprint servers
for research papers. These are repositories for preprints in biological sciences,
medical sciences, and chemical sciences respectively.

Usage:
    python use_case_3_biorxiv_search.py --server biorxiv --keywords examples/data/covid_research.json
    python use_case_3_biorxiv_search.py --server medrxiv --sample --output medrxiv_results.jsonl
    python use_case_3_biorxiv_search.py --download-dumps --server all
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from loguru import logger


def download_server_dumps(servers: List[str]):
    """Download dumps for specified servers."""
    from paperscraper.get_dumps import biorxiv, medrxiv, chemrxiv

    dump_functions = {
        'biorxiv': biorxiv,
        'medrxiv': medrxiv,
        'chemrxiv': chemrxiv
    }

    for server in servers:
        if server in dump_functions:
            logger.info(f"Downloading {server} dump... This may take a while.")
            try:
                dump_functions[server]()
                logger.success(f"{server} dump downloaded successfully!")
            except Exception as e:
                logger.error(f"Failed to download {server} dump: {e}")
        else:
            logger.error(f"Unknown server: {server}")


def search_preprints(server: str, keywords: List[List[str]], output_filepath: str):
    """Search preprints on specified server."""
    try:
        if server == 'biorxiv':
            from paperscraper.load_dumps import QUERY_FN_DICT
            QUERY_FN_DICT['biorxiv'](keywords, output_filepath=output_filepath)
        elif server == 'medrxiv':
            from paperscraper.load_dumps import QUERY_FN_DICT
            QUERY_FN_DICT['medrxiv'](keywords, output_filepath=output_filepath)
        elif server == 'chemrxiv':
            from paperscraper.load_dumps import QUERY_FN_DICT
            QUERY_FN_DICT['chemrxiv'](keywords, output_filepath=output_filepath)
        else:
            raise ValueError(f"Unsupported server: {server}")

    except Exception as e:
        if "No dump found" in str(e):
            logger.error(f"No dump found for {server}. Please download dumps first:")
            logger.error(f"  python {__file__} --download-dumps --server {server}")
        else:
            raise


def load_keywords_from_file(filepath: str) -> List[List[str]]:
    """Load keyword groups from JSON file."""
    with open(filepath, 'r') as f:
        keywords = json.load(f)

    if not isinstance(keywords, list):
        raise ValueError("Keywords file must contain a list of keyword groups")

    return keywords


def create_sample_keywords(server: str) -> List[List[str]]:
    """Create sample keywords based on server type."""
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


def main():
    parser = argparse.ArgumentParser(description="Search bioRxiv/medRxiv/chemRxiv preprint servers")

    # Server selection
    parser.add_argument(
        "--server", "-s",
        type=str,
        choices=["biorxiv", "medrxiv", "chemrxiv"],
        help="Preprint server to search"
    )

    # Download dumps
    parser.add_argument(
        "--download-dumps",
        action="store_true",
        help="Download server dumps (required before first search)"
    )

    parser.add_argument(
        "--dump-server",
        type=str,
        choices=["biorxiv", "medrxiv", "chemrxiv", "all"],
        default="all",
        help="Which server dumps to download (default: all)"
    )

    # Query options
    query_group = parser.add_mutually_exclusive_group()
    query_group.add_argument(
        "--keywords",
        type=str,
        help="Path to JSON file containing keyword groups for Boolean search"
    )
    query_group.add_argument(
        "--sample",
        action="store_true",
        help="Use sample keywords appropriate for the selected server"
    )

    # Output options
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output file path (auto-generated if not specified)"
    )

    # Date filtering
    parser.add_argument(
        "--start-date",
        type=str,
        help="Start date for search (format: YYYY-MM-DD)"
    )

    parser.add_argument(
        "--end-date",
        type=str,
        help="End date for search (format: YYYY-MM-DD)"
    )

    parser.add_argument(
        "--preview",
        action="store_true",
        help="Show preview of search parameters without executing"
    )

    args = parser.parse_args()

    logger.info("Starting preprint server search...")

    try:
        # Handle dump downloads
        if args.download_dumps:
            if args.dump_server == "all":
                servers_to_download = ["biorxiv", "medrxiv", "chemrxiv"]
            else:
                servers_to_download = [args.dump_server]

            download_server_dumps(servers_to_download)
            return 0

        # Validate arguments for search
        if not args.server:
            logger.error("Server selection is required for search. Use --server option.")
            return 1

        if not args.keywords and not args.sample:
            logger.error("Either --keywords or --sample is required for search.")
            return 1

        # Prepare keywords
        if args.keywords:
            keywords = load_keywords_from_file(args.keywords)
            logger.info(f"Loaded {len(keywords)} keyword groups from {args.keywords}")
        elif args.sample:
            keywords = create_sample_keywords(args.server)
            logger.info(f"Using sample keywords for {args.server}")

        logger.info(f"Keyword groups: {keywords}")

        # Prepare output filename
        if not args.output:
            args.output = f"{args.server}_results.jsonl"

        if args.preview:
            logger.info("Preview mode - showing search parameters:")
            logger.info(f"Server: {args.server}")
            logger.info(f"Keywords: {keywords}")
            logger.info(f"Output: {args.output}")
            if args.start_date:
                logger.info(f"Start date: {args.start_date}")
            if args.end_date:
                logger.info(f"End date: {args.end_date}")
            logger.info("To execute the search, remove --preview flag")
            return 0

        # Execute search
        logger.info(f"Searching {args.server} preprints...")

        # Handle date filtering if provided
        if args.start_date or args.end_date:
            logger.warning("Date filtering is not directly supported in this interface.")
            logger.warning("Consider using paperscraper.get_dumps with date parameters first.")

        search_preprints(args.server, keywords, args.output)

        if Path(args.output).exists():
            logger.success(f"Results saved to {args.output}")

            # Show summary
            with open(args.output, 'r') as f:
                lines = f.readlines()
                logger.info(f"Retrieved {len(lines)} papers from {args.server}")

                if lines:
                    first_paper = json.loads(lines[0])
                    logger.info(f"Sample paper: {first_paper.get('title', 'No title')}")
                    logger.info(f"  Authors: {first_paper.get('authors', 'No authors')}")
                    logger.info(f"  DOI: {first_paper.get('doi', 'No DOI')}")
                    logger.info(f"  Date: {first_paper.get('date', 'No date')}")
        else:
            logger.error("Output file was not created")
            return 1

    except Exception as e:
        logger.error(f"Error during preprint search: {e}")
        if "No dump found" in str(e):
            logger.error("Try downloading dumps first:")
            logger.error(f"  python {__file__} --download-dumps --server {args.server}")
        return 1

    logger.success(f"{args.server} search completed successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())