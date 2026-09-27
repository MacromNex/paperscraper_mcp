#!/usr/bin/env python3
"""
Citation Count Retrieval

This script demonstrates how to retrieve citation counts for research papers
using either DOI or paper title. It uses the Semantic Scholar API to get
citation information.

Usage:
    python use_case_4_citation_retrieval.py --doi "10.1038/s42256-023-00639-z"
    python use_case_4_citation_retrieval.py --title "Attention Is All You Need"
    python use_case_4_citation_retrieval.py --batch examples/data/papers_list.jsonl --output citations.jsonl
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Union

from paperscraper.citations import get_citations_by_doi, get_citations_from_title
from loguru import logger


def process_single_paper(identifier: str, identifier_type: str) -> Dict[str, Union[str, int]]:
    """Process a single paper and get citation count.

    Args:
        identifier: DOI or title of the paper
        identifier_type: Either 'doi' or 'title'

    Returns:
        Dictionary with paper info and citation count
    """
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
            citations = get_citations_from_title(identifier)
        else:
            raise ValueError(f"Invalid identifier type: {identifier_type}")

        result['citations'] = citations
        logger.info(f"Found {citations} citations for {identifier_type}: {identifier}")

    except Exception as e:
        result['status'] = 'error'
        result['error'] = str(e)
        logger.error(f"Error getting citations for {identifier}: {e}")

    return result


def process_batch_file(input_file: str, output_file: str, delay: float = 1.0) -> List[Dict]:
    """Process a batch file of papers and retrieve citations.

    Expected input format (JSONL):
    {"doi": "10.1038/nature12373", "title": "Example Paper Title"}
    or
    {"title": "Another Paper Title"}
    or
    {"doi": "10.1016/j.cell.2020.04.011"}

    Args:
        input_file: Path to input JSONL file
        output_file: Path to output JSONL file
        delay: Delay between requests in seconds (to avoid rate limiting)

    Returns:
        List of results
    """
    results = []

    with open(input_file, 'r') as f:
        lines = f.readlines()

    logger.info(f"Processing {len(lines)} papers from {input_file}")

    with open(output_file, 'w') as out_f:
        for i, line in enumerate(lines, 1):
            try:
                paper = json.loads(line.strip())
                logger.info(f"Processing paper {i}/{len(lines)}")

                # Determine identifier type and value
                if 'doi' in paper and paper['doi']:
                    identifier = paper['doi']
                    identifier_type = 'doi'
                elif 'title' in paper and paper['title']:
                    identifier = paper['title']
                    identifier_type = 'title'
                else:
                    logger.error(f"Paper {i} has no valid DOI or title")
                    continue

                # Get citations
                result = process_single_paper(identifier, identifier_type)

                # Add original paper data
                result.update(paper)

                results.append(result)

                # Save result immediately
                out_f.write(json.dumps(result) + '\n')
                out_f.flush()

                # Rate limiting
                if i < len(lines):  # Don't wait after the last request
                    time.sleep(delay)

            except Exception as e:
                logger.error(f"Error processing line {i}: {e}")
                continue

    return results


def create_sample_papers_file(filepath: str):
    """Create a sample papers file for batch processing."""
    sample_papers = [
        {
            "doi": "10.1038/s42256-023-00639-z",
            "title": "Regression Transformer enables concurrent sequence regression and generation for molecular language modelling"
        },
        {
            "title": "Attention Is All You Need"
        },
        {
            "doi": "10.1038/nature14539",
            "title": "Human-level control through deep reinforcement learning"
        },
        {
            "title": "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding"
        },
        {
            "doi": "10.1126/science.aal2566"
        }
    ]

    with open(filepath, 'w') as f:
        for paper in sample_papers:
            f.write(json.dumps(paper) + '\n')

    logger.info(f"Created sample papers file: {filepath}")


def main():
    parser = argparse.ArgumentParser(description="Retrieve citation counts for research papers")

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--doi",
        type=str,
        help="DOI of the paper (e.g., '10.1038/s42256-023-00639-z')"
    )
    input_group.add_argument(
        "--title",
        type=str,
        help="Title of the paper"
    )
    input_group.add_argument(
        "--batch",
        type=str,
        help="Path to JSONL file containing papers to process"
    )
    input_group.add_argument(
        "--create-sample",
        type=str,
        help="Create sample papers file at specified path"
    )

    # Output options
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output file path (for batch processing)"
    )

    # Rate limiting
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Delay between requests in seconds (default: 1.0)"
    )

    # Display options
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Verbose output"
    )

    args = parser.parse_args()

    if args.create_sample:
        create_sample_papers_file(args.create_sample)
        return 0

    logger.info("Starting citation retrieval...")

    try:
        if args.doi or args.title:
            # Single paper processing
            if args.doi:
                result = process_single_paper(args.doi, 'doi')
            else:
                result = process_single_paper(args.title, 'title')

            if result['status'] == 'success':
                logger.success(f"Citation count: {result['citations']}")
                if args.verbose:
                    print(json.dumps(result, indent=2))
            else:
                logger.error(f"Failed to get citations: {result.get('error', 'Unknown error')}")
                return 1

        elif args.batch:
            # Batch processing
            if not args.output:
                args.output = args.batch.replace('.jsonl', '_citations.jsonl')

            if not Path(args.batch).exists():
                logger.error(f"Input file does not exist: {args.batch}")
                return 1

            results = process_batch_file(args.batch, args.output, args.delay)

            # Summary statistics
            successful = [r for r in results if r['status'] == 'success']
            failed = [r for r in results if r['status'] == 'error']

            logger.success(f"Batch processing completed!")
            logger.info(f"Total papers processed: {len(results)}")
            logger.info(f"Successful: {len(successful)}")
            logger.info(f"Failed: {len(failed)}")

            if successful:
                total_citations = sum(r['citations'] for r in successful)
                avg_citations = total_citations / len(successful)
                logger.info(f"Total citations: {total_citations}")
                logger.info(f"Average citations per paper: {avg_citations:.1f}")

                # Top cited papers
                top_papers = sorted(successful, key=lambda x: x['citations'], reverse=True)[:3]
                logger.info("Top 3 most cited papers:")
                for i, paper in enumerate(top_papers, 1):
                    title = paper.get('title', paper.get('doi', paper['identifier']))
                    logger.info(f"  {i}. {title[:80]}... ({paper['citations']} citations)")

            if args.output:
                logger.success(f"Results saved to {args.output}")

    except KeyboardInterrupt:
        logger.info("Processing interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Error during citation retrieval: {e}")
        return 1

    logger.success("Citation retrieval completed successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())