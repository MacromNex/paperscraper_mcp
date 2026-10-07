#!/usr/bin/env python3
"""
Script: impact_factor_lookup.py
Description: Search for journal impact factors using fuzzy search and filtering

Original Use Case: examples/use_case_6_impact_factor.py
Dependencies Removed: loguru (replaced with standard logging), simplified batch processing

Usage:
    python scripts/impact_factor_lookup.py --input <journal_name> --output <output_file>

Example:
    python scripts/impact_factor_lookup.py --input "Nature" --output results/nature_if.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any, Union

# Essential paperscraper imports (required for functionality)
from paperscraper.impact import Impactor
from lib.config import normalize_script_config

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "threshold": 80,  # Fuzzy search threshold (100=exact, lower=more fuzzy)
    "sort_by": "impact",
    "return_all": False,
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
def search_impact_factor(
    query: str,
    threshold: int = 80,
    min_impact: Optional[float] = None,
    max_impact: Optional[float] = None,
    sort_by: str = 'impact',
    return_all: bool = False
) -> List[Dict]:
    """
    Search for journal impact factors.
    Simplified from original examples/use_case_6_impact_factor.py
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

        logging.info(f"Found {len(results)} journals matching '{query}'")
        return results

    except Exception as e:
        logging.error(f"Error searching for impact factor: {e}")
        return []

def process_journal_list(
    journals: List[str],
    threshold: int = 80,
    min_impact: Optional[float] = None,
    max_impact: Optional[float] = None
) -> List[Dict]:
    """Process a list of journal names and get their impact factors."""
    all_results = []
    impactor = Impactor()

    for i, journal in enumerate(journals, 1):
        logging.info(f"Processing {i}/{len(journals)}: {journal}")

        try:
            # Build search parameters conditionally
            search_params = {
                'threshold': threshold,
                'sort_by': 'score',
                'return_all': True
            }

            if min_impact is not None:
                search_params['min_impact'] = min_impact
            if max_impact is not None:
                search_params['max_impact'] = max_impact

            results = impactor.search(journal, **search_params)

            record = {
                'query': journal,
                'matches': results,
                'match_count': len(results),
                'best_match': results[0] if results else None
            }

            all_results.append(record)

            if results:
                best = results[0]
                logging.info(f"  Best match: {best['journal']} (IF: {best['factor']}, Score: {best['score']})")
            else:
                logging.warning(f"  No matches found for: {journal}")

        except Exception as e:
            logging.error(f"Error processing {journal}: {e}")
            # Add error record
            all_results.append({
                'query': journal,
                'matches': [],
                'match_count': 0,
                'best_match': None,
                'error': str(e)
            })
            continue

    return all_results

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_impact_factor_lookup(
    input_data: Union[str, List[str]],
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for journal impact factor lookup.

    Args:
        input_data: Journal name string or list of journal names
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Search results
            - output_file: Path to output file (if saved)
            - metadata: Execution metadata
            - summary: Search summary

    Example:
        >>> result = run_impact_factor_lookup("Nature")
        >>> print(result['summary']['total_matches'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **normalize_script_config(config), **kwargs}

    try:
        if isinstance(input_data, str):
            # Single journal search
            results = search_impact_factor(
                input_data,
                threshold=config.get('threshold', 80),
                min_impact=config.get('min_impact'),
                max_impact=config.get('max_impact'),
                sort_by=config.get('sort_by', 'impact'),
                return_all=config.get('return_all', False)
            )

            # Generate summary
            summary = {
                "status": "success" if results else "no_matches",
                "total_queries": 1,
                "total_matches": len(results),
                "query": input_data
            }

            if results:
                factors = [r['factor'] for r in results]
                summary.update({
                    "highest_if": max(factors),
                    "lowest_if": min(factors),
                    "average_if": round(sum(factors) / len(factors), 2),
                    "best_match": results[0]
                })

            final_result = results

        else:
            # Batch processing
            batch_results = process_journal_list(
                input_data,
                threshold=config.get('threshold', 80),
                min_impact=config.get('min_impact'),
                max_impact=config.get('max_impact')
            )

            # Generate summary statistics
            total_queries = len(batch_results)
            successful = [r for r in batch_results if r['match_count'] > 0]
            failed = [r for r in batch_results if r['match_count'] == 0]

            summary = {
                "status": "success",
                "total_queries": total_queries,
                "successful_queries": len(successful),
                "failed_queries": len(failed),
                "total_matches": sum(r['match_count'] for r in batch_results)
            }

            if successful:
                # Get all best matches and their impact factors
                best_matches = [r['best_match'] for r in successful if r['best_match']]
                if best_matches:
                    factors = [m['factor'] for m in best_matches]
                    summary.update({
                        "highest_if": max(factors),
                        "lowest_if": min(factors),
                        "average_if": round(sum(factors) / len(factors), 2),
                        "top_journal": max(best_matches, key=lambda x: x['factor'])
                    })

            final_result = batch_results

        # Save to file if requested
        output_path = None
        if output_file:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w') as f:
                json.dump(final_result, f, indent=2)

        return {
            "result": final_result,
            "output_file": str(output_path) if output_path else None,
            "metadata": {
                "input_data": input_data,
                "config": config
            },
            "summary": summary
        }

    except Exception as e:
        logging.error(f"Error during impact factor lookup: {e}")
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
                           help='Journal name or path to file with journal names')
    input_group.add_argument('--journal', '-j',
                           help='Single journal name to search for')
    input_group.add_argument('--search', '-s',
                           help='Search term (can match multiple journals)')

    parser.add_argument('--output', '-o',
                       help='Output file path (JSON format)')
    parser.add_argument('--config', '-c',
                       help='Config file (JSON)')

    # Search parameters
    parser.add_argument('--threshold', '-t', type=int, default=80,
                       help='Fuzzy search threshold (100=exact, lower=more fuzzy)')
    parser.add_argument('--min-impact', type=float,
                       help='Minimum impact factor filter')
    parser.add_argument('--max-impact', type=float,
                       help='Maximum impact factor filter')
    parser.add_argument('--sort-by',
                       choices=['impact', 'score', 'journal'],
                       default='impact',
                       help='Sort results by')
    parser.add_argument('--return-all', action='store_true',
                       help='Return all available fields')
    parser.add_argument('--top-n', type=int, default=10,
                       help='Number of top results to display')
    parser.add_argument('--format',
                       choices=['table', 'json'],
                       default='table',
                       help='Output display format')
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
        if input_path.exists():
            # Load journal names from file
            journals = []
            if input_path.suffix == '.json':
                with open(input_path) as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        journals = data
                    else:
                        journals = [data]
            else:
                # Text file with one journal per line
                with open(input_path) as f:
                    journals = [line.strip() for line in f if line.strip()]

            if not journals:
                logging.error("No valid journal names found in input file")
                return 1

            input_data = journals
            logging.info(f"Loaded {len(journals)} journal names from {args.input}")
        else:
            # Treat as journal name
            input_data = args.input
            logging.info(f"Using journal name: {args.input}")
    elif args.journal:
        input_data = args.journal
        logging.info(f"Using journal name: {args.journal}")
    elif args.search:
        input_data = args.search
        logging.info(f"Using search term: {args.search}")

    # Override config with CLI args
    cli_config = {}
    if args.threshold != 80:
        cli_config['threshold'] = args.threshold
    if args.min_impact is not None:
        cli_config['min_impact'] = args.min_impact
    if args.max_impact is not None:
        cli_config['max_impact'] = args.max_impact
    if args.sort_by != 'impact':
        cli_config['sort_by'] = args.sort_by
    if args.return_all:
        cli_config['return_all'] = args.return_all

    # Merge configs
    final_config = {**(config or {}), **cli_config}

    # Run search
    result = run_impact_factor_lookup(
        input_data=input_data,
        output_file=args.output,
        config=final_config
    )

    # Display results
    if result['summary']['status'] in ['success', 'no_matches']:
        if isinstance(result['result'], list) and isinstance(input_data, list):
            # Batch results
            logging.info(f"✅ Success: Processed {result['summary']['total_queries']} journals")
            logging.info(f"📊 Found matches for {result['summary']['successful_queries']} journals")
            logging.info(f"📈 Total matches: {result['summary']['total_matches']}")

            if result['summary']['successful_queries'] > 0:
                logging.info(f"🏆 Highest IF: {result['summary']['highest_if']}")
                logging.info(f"📉 Lowest IF: {result['summary']['lowest_if']}")
                logging.info(f"📊 Average IF: {result['summary']['average_if']}")

                # Show top journal
                top_journal = result['summary'].get('top_journal')
                if top_journal:
                    logging.info(f"🥇 Top journal: {top_journal['journal']} (IF: {top_journal['factor']})")

        else:
            # Single result
            if result['summary']['status'] == 'success':
                logging.info(f"✅ Success: Found {result['summary']['total_matches']} matches")

                # Display results
                results = result['result'][:args.top_n]

                if args.format == 'json':
                    print(json.dumps(results, indent=2))
                else:
                    # Table format
                    print(f"\nTop {len(results)} results for '{result['summary']['query']}':")
                    print(f"{'Rank':<4} {'Journal':<50} {'IF':<8} {'Score':<6}")
                    print("-" * 70)
                    for i, res in enumerate(results, 1):
                        journal = res['journal'][:47] + "..." if len(res['journal']) > 50 else res['journal']
                        print(f"{i:<4} {journal:<50} {res['factor']:<8.2f} {res['score']:<6}")

                    if result['summary']['total_matches'] > 0:
                        logging.info(f"\n📊 Summary: {result['summary']['total_matches']} matches found")
                        logging.info(f"🏆 Highest IF: {result['summary']['highest_if']}")
                        logging.info(f"📉 Lowest IF: {result['summary']['lowest_if']}")
                        logging.info(f"📊 Average IF: {result['summary']['average_if']}")
            else:
                logging.warning(f"⚠️  No matches found for: {result['summary']['query']}")

        if result.get('output_file'):
            logging.info(f"Results saved to: {result['output_file']}")
    else:
        logging.error(f"❌ Error: {result['summary'].get('error', 'Unknown error')}")
        return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())
