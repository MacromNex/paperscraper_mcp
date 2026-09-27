#!/usr/bin/env python3
"""
Journal Impact Factor Lookup

This script demonstrates how to search for journal impact factors using
the Impact Factor database. It supports fuzzy search and filtering by
impact factor ranges.

Usage:
    python use_case_6_impact_factor.py --journal "Nature"
    python use_case_6_impact_factor.py --search "machine learning" --min-impact 5 --max-impact 20
    python use_case_6_impact_factor.py --batch examples/data/journal_list.txt --output impact_factors.jsonl
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

from paperscraper.impact import Impactor
from loguru import logger


def search_impact_factor(query: str, threshold: int = 80, min_impact: Optional[float] = None,
                        max_impact: Optional[float] = None, sort_by: str = 'impact',
                        return_all: bool = False) -> List[Dict]:
    """Search for journal impact factors.

    Args:
        query: Journal name or search term
        threshold: Fuzzy search threshold (100 = exact match, lower = more fuzzy)
        min_impact: Minimum impact factor
        max_impact: Maximum impact factor
        sort_by: Sort results by 'impact', 'score', or 'journal'
        return_all: Return all available fields

    Returns:
        List of matching journals with impact factors
    """
    impactor = Impactor()

    try:
        # Build search parameters, only including non-None values
        search_params = {
            'threshold': threshold,
            'sort_by': sort_by,
            'return_all': return_all
        }

        if min_impact is not None:
            search_params['min_impact'] = min_impact
        if max_impact is not None:
            search_params['max_impact'] = max_impact

        results = impactor.search(query, **search_params)

        logger.info(f"Found {len(results)} journals matching '{query}'")

        # Display results
        if results:
            logger.info("Search results:")
            for i, result in enumerate(results[:10], 1):  # Show top 10
                journal = result['journal']
                factor = result['factor']
                score = result['score']
                logger.info(f"  {i}. {journal} (IF: {factor}, Score: {score})")

            if len(results) > 10:
                logger.info(f"  ... and {len(results) - 10} more")

        return results

    except Exception as e:
        logger.error(f"Error searching for impact factor: {e}")
        return []


def process_journal_list(input_file: str, output_file: str, threshold: int = 80,
                        min_impact: Optional[float] = None, max_impact: Optional[float] = None) -> List[Dict]:
    """Process a list of journal names and get their impact factors.

    Args:
        input_file: Text file with one journal name per line
        output_file: Output JSONL file
        threshold: Fuzzy search threshold
        min_impact: Minimum impact factor filter
        max_impact: Maximum impact factor filter

    Returns:
        List of results
    """
    all_results = []

    with open(input_file, 'r') as f:
        journals = [line.strip() for line in f if line.strip()]

    logger.info(f"Processing {len(journals)} journal names from {input_file}")

    impactor = Impactor()

    with open(output_file, 'w') as out_f:
        for i, journal in enumerate(journals, 1):
            logger.info(f"Processing {i}/{len(journals)}: {journal}")

            try:
                results = impactor.search(
                    journal,
                    threshold=threshold,
                    min_impact=min_impact,
                    max_impact=max_impact,
                    sort_by='score',
                    return_all=True
                )

                record = {
                    'query': journal,
                    'matches': results,
                    'match_count': len(results),
                    'best_match': results[0] if results else None
                }

                all_results.append(record)

                # Save result immediately
                out_f.write(json.dumps(record) + '\n')
                out_f.flush()

                if results:
                    best = results[0]
                    logger.info(f"  Best match: {best['journal']} (IF: {best['factor']}, Score: {best['score']})")
                else:
                    logger.warning(f"  No matches found for: {journal}")

            except Exception as e:
                logger.error(f"Error processing {journal}: {e}")
                continue

    return all_results


def create_sample_journal_list(filepath: str):
    """Create a sample journal list file."""
    sample_journals = [
        "Nature",
        "Science",
        "Cell",
        "Nature Communications",
        "PLOS ONE",
        "Journal of Machine Learning Research",
        "Neural Networks",
        "Bioinformatics",
        "Nature Biotechnology",
        "The Lancet",
        "New England Journal of Medicine",
        "Nature Medicine",
        "Proceedings of the National Academy of Sciences",
        "Nature Methods",
        "Nature Genetics"
    ]

    with open(filepath, 'w') as f:
        for journal in sample_journals:
            f.write(journal + '\n')

    logger.info(f"Created sample journal list: {filepath}")


def main():
    parser = argparse.ArgumentParser(description="Search for journal impact factors")

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--journal", "-j",
        type=str,
        help="Single journal name to search for"
    )
    input_group.add_argument(
        "--search", "-s",
        type=str,
        help="Search term (can match multiple journals)"
    )
    input_group.add_argument(
        "--batch",
        type=str,
        help="Text file with journal names (one per line)"
    )
    input_group.add_argument(
        "--create-sample",
        type=str,
        help="Create sample journal list file at specified path"
    )

    # Search parameters
    parser.add_argument(
        "--threshold", "-t",
        type=int,
        default=80,
        help="Fuzzy search threshold (100=exact, lower=more fuzzy, default: 80)"
    )

    parser.add_argument(
        "--min-impact",
        type=float,
        help="Minimum impact factor filter"
    )

    parser.add_argument(
        "--max-impact",
        type=float,
        help="Maximum impact factor filter"
    )

    parser.add_argument(
        "--sort-by",
        type=str,
        choices=['impact', 'score', 'journal'],
        default='impact',
        help="Sort results by (default: impact)"
    )

    # Output options
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output JSONL file (for batch processing)"
    )

    parser.add_argument(
        "--return-all",
        action="store_true",
        help="Return all available fields (journal_abbr, eissn, etc.)"
    )

    parser.add_argument(
        "--top-n",
        type=int,
        default=10,
        help="Number of top results to display (default: 10)"
    )

    # Display options
    parser.add_argument(
        "--format",
        type=str,
        choices=['table', 'json'],
        default='table',
        help="Output format (default: table)"
    )

    args = parser.parse_args()

    if args.create_sample:
        create_sample_journal_list(args.create_sample)
        return 0

    logger.info("Starting impact factor search...")

    try:
        if args.journal or args.search:
            # Single journal or search term
            query = args.journal or args.search
            results = search_impact_factor(
                query,
                args.threshold,
                args.min_impact,
                args.max_impact,
                args.sort_by,
                args.return_all
            )

            if not results:
                logger.warning("No journals found matching your criteria")
                return 1

            # Display results
            top_results = results[:args.top_n]

            if args.format == 'json':
                print(json.dumps(top_results, indent=2))
            else:
                # Table format
                logger.success(f"Top {len(top_results)} results:")
                print(f"\n{'Rank':<4} {'Journal':<50} {'IF':<8} {'Score':<6}")
                print("-" * 70)
                for i, result in enumerate(top_results, 1):
                    journal = result['journal'][:47] + "..." if len(result['journal']) > 50 else result['journal']
                    print(f"{i:<4} {journal:<50} {result['factor']:<8} {result['score']:<6}")

                # Summary statistics
                factors = [r['factor'] for r in results]
                logger.info(f"\nSummary statistics:")
                logger.info(f"  Total matches: {len(results)}")
                logger.info(f"  Highest IF: {max(factors):.2f}")
                logger.info(f"  Lowest IF: {min(factors):.2f}")
                logger.info(f"  Average IF: {sum(factors) / len(factors):.2f}")

        elif args.batch:
            # Batch processing
            if not Path(args.batch).exists():
                logger.error(f"Input file does not exist: {args.batch}")
                return 1

            if not args.output:
                args.output = args.batch.replace('.txt', '_impact_factors.jsonl')

            results = process_journal_list(
                args.batch,
                args.output,
                args.threshold,
                args.min_impact,
                args.max_impact
            )

            # Summary statistics
            total_queries = len(results)
            successful = [r for r in results if r['match_count'] > 0]
            failed = [r for r in results if r['match_count'] == 0]

            logger.success("Batch processing completed!")
            logger.info(f"Total journals processed: {total_queries}")
            logger.info(f"Found matches: {len(successful)}")
            logger.info(f"No matches: {len(failed)}")

            if successful:
                # Top journals by impact factor
                best_matches = [r['best_match'] for r in successful if r['best_match']]
                top_journals = sorted(best_matches, key=lambda x: x['factor'], reverse=True)[:5]

                logger.info("\nTop 5 highest impact factor journals found:")
                for i, journal in enumerate(top_journals, 1):
                    logger.info(f"  {i}. {journal['journal']} (IF: {journal['factor']})")

            logger.success(f"Results saved to {args.output}")

    except Exception as e:
        logger.error(f"Error during impact factor search: {e}")
        return 1

    logger.success("Impact factor search completed successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())