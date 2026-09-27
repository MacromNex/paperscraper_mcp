#!/usr/bin/env python3
"""
PubMed Literature Search

This script demonstrates how to search PubMed database for academic papers
using keyword-based Boolean queries. It supports complex queries with multiple
keyword groups using AND/OR logic.

Usage:
    python use_case_1_pubmed_search.py --query "COVID-19 AND machine learning" --output results.jsonl
    python use_case_1_pubmed_search.py --keywords examples/data/covid_ai_keywords.json --max-papers 100
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from paperscraper.pubmed import get_and_dump_pubmed_papers, get_pubmed_papers
from loguru import logger


def load_keywords_from_file(filepath: str) -> List[List[str]]:
    """Load keyword groups from JSON file.

    Expected format:
    [
        ["COVID-19", "SARS-CoV-2"],
        ["machine learning", "deep learning", "artificial intelligence"],
        ["medical imaging", "radiology"]
    ]
    """
    with open(filepath, 'r') as f:
        keywords = json.load(f)

    if not isinstance(keywords, list):
        raise ValueError("Keywords file must contain a list of keyword groups")

    return keywords


def create_sample_keywords() -> List[List[str]]:
    """Create sample keywords for COVID-19 and AI medical imaging research."""
    return [
        ["COVID-19", "SARS-CoV-2", "coronavirus"],
        ["artificial intelligence", "machine learning", "deep learning"],
        ["medical imaging", "radiology", "CT scan", "X-ray"]
    ]


def main():
    parser = argparse.ArgumentParser(description="Search PubMed for academic papers")

    # Query options (mutually exclusive)
    query_group = parser.add_mutually_exclusive_group(required=True)
    query_group.add_argument(
        "--query",
        type=str,
        help="Simple query string (e.g., 'COVID-19 AND machine learning')"
    )
    query_group.add_argument(
        "--keywords",
        type=str,
        help="Path to JSON file containing keyword groups for Boolean search"
    )
    query_group.add_argument(
        "--sample",
        action="store_true",
        help="Use sample keywords for COVID-19 AI medical imaging research"
    )

    # Output options
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="pubmed_results.jsonl",
        help="Output file path (default: pubmed_results.jsonl)"
    )

    # Search parameters
    parser.add_argument(
        "--max-papers", "-n",
        type=int,
        default=50,
        help="Maximum number of papers to retrieve (default: 50)"
    )

    parser.add_argument(
        "--start-date",
        type=str,
        help="Start date for search (format: YYYY/MM/DD)"
    )

    parser.add_argument(
        "--end-date",
        type=str,
        help="End date for search (format: YYYY/MM/DD)"
    )

    parser.add_argument(
        "--fields",
        type=str,
        nargs="+",
        default=["title", "abstract", "authors", "journal", "doi", "pubdate"],
        help="Fields to retrieve (default: title, abstract, authors, journal, doi, pubdate)"
    )

    parser.add_argument(
        "--preview",
        action="store_true",
        help="Preview results without saving to file"
    )

    args = parser.parse_args()

    logger.info("Starting PubMed search...")

    try:
        # Prepare query
        if args.query:
            # Simple string query
            logger.info(f"Using simple query: {args.query}")
            if args.preview:
                results = get_pubmed_papers(
                    args.query,
                    fields=args.fields,
                    max_results=args.max_papers
                )
                logger.info(f"Found {len(results)} papers")
                print("\nFirst 3 results:")
                print(results.head(3).to_string())
            else:
                # Note: get_and_dump_pubmed_papers expects keyword format
                # Convert simple query to single keyword group
                keywords = [[args.query]]
                get_and_dump_pubmed_papers(
                    keywords,
                    output_filepath=args.output,
                    max_results=args.max_papers
                )

        elif args.keywords:
            # Load from file
            keywords = load_keywords_from_file(args.keywords)
            logger.info(f"Loaded {len(keywords)} keyword groups from {args.keywords}")

        elif args.sample:
            # Use sample keywords
            keywords = create_sample_keywords()
            logger.info("Using sample COVID-19 + AI + Medical Imaging keywords")

        if args.keywords or args.sample:
            logger.info(f"Keyword groups: {keywords}")

            if args.preview:
                # For preview, we need to convert keywords to query format
                # This is a simplified approach for preview
                from paperscraper.pubmed.utils import get_query_from_keywords_and_date
                query = get_query_from_keywords_and_date(
                    keywords,
                    start_date=args.start_date,
                    end_date=args.end_date
                )
                results = get_pubmed_papers(
                    query,
                    fields=args.fields,
                    max_results=args.max_papers
                )
                logger.info(f"Found {len(results)} papers")
                print("\nFirst 3 results:")
                print(results.head(3).to_string())
            else:
                get_and_dump_pubmed_papers(
                    keywords,
                    output_filepath=args.output,
                    max_results=args.max_papers,
                    start_date=args.start_date,
                    end_date=args.end_date
                )

        if not args.preview:
            if Path(args.output).exists():
                logger.success(f"Results saved to {args.output}")

                # Show summary
                with open(args.output, 'r') as f:
                    lines = f.readlines()
                    logger.info(f"Retrieved {len(lines)} papers")

                    if lines:
                        first_paper = json.loads(lines[0])
                        logger.info(f"Sample paper: {first_paper.get('title', 'No title')}")
            else:
                logger.error("Output file was not created")
                return 1

    except Exception as e:
        logger.error(f"Error during PubMed search: {e}")
        return 1

    logger.success("PubMed search completed successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())