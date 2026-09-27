#!/usr/bin/env python3
"""
arXiv Preprint Search

This script demonstrates how to search arXiv for preprints and research papers.
arXiv is a repository of scientific papers in physics, mathematics, computer science,
quantitative biology, quantitative finance, statistics, electrical engineering and systems science, and economics.

Usage:
    python use_case_2_arxiv_search.py --query "machine learning" --output arxiv_ml.jsonl
    python use_case_2_arxiv_search.py --keywords examples/data/ml_bio_keywords.json --max-papers 100
    python use_case_2_arxiv_search.py --sample --category "q-bio" --max-papers 50
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from paperscraper.arxiv import get_and_dump_arxiv_papers
from loguru import logger


def load_keywords_from_file(filepath: str) -> List[List[str]]:
    """Load keyword groups from JSON file.

    Expected format:
    [
        ["machine learning", "deep learning"],
        ["biology", "bioinformatics", "computational biology"],
        ["protein", "structure", "prediction"]
    ]
    """
    with open(filepath, 'r') as f:
        keywords = json.load(f)

    if not isinstance(keywords, list):
        raise ValueError("Keywords file must contain a list of keyword groups")

    return keywords


def create_sample_keywords() -> List[List[str]]:
    """Create sample keywords for machine learning in biology research."""
    return [
        ["machine learning", "deep learning", "artificial intelligence"],
        ["biology", "bioinformatics", "computational biology"],
        ["protein", "gene", "genomics", "proteomics"]
    ]


def create_ml_keywords() -> List[List[str]]:
    """Create sample keywords for general machine learning research."""
    return [
        ["machine learning", "deep learning"],
        ["neural network", "transformer", "attention"],
        ["computer vision", "natural language processing", "reinforcement learning"]
    ]


def main():
    parser = argparse.ArgumentParser(description="Search arXiv for research papers")

    # Query options (mutually exclusive)
    query_group = parser.add_mutually_exclusive_group(required=True)
    query_group.add_argument(
        "--query",
        type=str,
        help="Simple query string (e.g., 'machine learning biology')"
    )
    query_group.add_argument(
        "--keywords",
        type=str,
        help="Path to JSON file containing keyword groups for Boolean search"
    )
    query_group.add_argument(
        "--sample",
        action="store_true",
        help="Use sample keywords for machine learning in biology"
    )
    query_group.add_argument(
        "--ml-sample",
        action="store_true",
        help="Use sample keywords for general machine learning"
    )

    # Output options
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="arxiv_results.jsonl",
        help="Output file path (default: arxiv_results.jsonl)"
    )

    # Search parameters
    parser.add_argument(
        "--max-papers", "-n",
        type=int,
        default=50,
        help="Maximum number of papers to retrieve (default: 50)"
    )

    parser.add_argument(
        "--category",
        type=str,
        help="arXiv category to search in (e.g., cs.AI, q-bio, stat.ML)"
    )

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
        "--sort-by",
        type=str,
        choices=["relevance", "lastUpdatedDate", "submittedDate"],
        default="relevance",
        help="Sort results by (default: relevance)"
    )

    parser.add_argument(
        "--backend",
        type=str,
        choices=["api", "local"],
        default="api",
        help="Backend to use: 'api' for online search, 'local' for local dump search"
    )

    parser.add_argument(
        "--preview",
        action="store_true",
        help="Show preview of results without saving"
    )

    args = parser.parse_args()

    logger.info("Starting arXiv search...")

    try:
        # Prepare query
        if args.query:
            # Convert simple query to keyword format
            keywords = [[args.query]]
            logger.info(f"Using simple query: {args.query}")

        elif args.keywords:
            # Load from file
            keywords = load_keywords_from_file(args.keywords)
            logger.info(f"Loaded {len(keywords)} keyword groups from {args.keywords}")

        elif args.sample:
            # Use sample keywords for ML in biology
            keywords = create_sample_keywords()
            logger.info("Using sample machine learning in biology keywords")

        elif args.ml_sample:
            # Use sample keywords for general ML
            keywords = create_ml_keywords()
            logger.info("Using sample machine learning keywords")

        logger.info(f"Keyword groups: {keywords}")

        # Build search parameters
        search_params = {
            'keywords': keywords,
            'output_filepath': args.output,
            'max_results': args.max_papers,
            'backend': args.backend
        }

        # Add optional parameters
        if args.category:
            search_params['category'] = args.category
            logger.info(f"Searching in category: {args.category}")

        if args.start_date:
            search_params['start_date'] = args.start_date

        if args.end_date:
            search_params['end_date'] = args.end_date

        if args.sort_by != "relevance":
            search_params['sort_by'] = args.sort_by

        if args.preview:
            logger.info("Preview mode - showing search parameters:")
            logger.info(f"Keywords: {keywords}")
            logger.info(f"Max papers: {args.max_papers}")
            logger.info(f"Category: {args.category or 'All categories'}")
            logger.info(f"Backend: {args.backend}")
            logger.info("To execute the search, remove --preview flag")
            return 0

        # Execute search
        logger.info(f"Searching arXiv with backend: {args.backend}")
        get_and_dump_arxiv_papers(**search_params)

        if Path(args.output).exists():
            logger.success(f"Results saved to {args.output}")

            # Show summary
            with open(args.output, 'r') as f:
                lines = f.readlines()
                logger.info(f"Retrieved {len(lines)} papers")

                if lines:
                    first_paper = json.loads(lines[0])
                    logger.info(f"Sample paper: {first_paper.get('title', 'No title')}")
                    logger.info(f"  Authors: {first_paper.get('authors', 'No authors')}")
                    logger.info(f"  Category: {first_paper.get('categories', 'No category')}")
        else:
            logger.error("Output file was not created")
            return 1

    except Exception as e:
        logger.error(f"Error during arXiv search: {e}")
        logger.error("If using local backend, you may need to download arXiv dump first:")
        logger.error("  from paperscraper.get_dumps import arxiv")
        logger.error("  arxiv(start_date='2024-01-01')")
        return 1

    logger.success("arXiv search completed successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())