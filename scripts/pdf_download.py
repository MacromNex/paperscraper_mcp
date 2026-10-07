#!/usr/bin/env python3
"""
Script: pdf_download.py
Description: Download full-text PDFs and XMLs of research papers using DOIs from various sources

Original Use Case: examples/use_case_5_pdf_download.py
Dependencies Removed: loguru (replaced with standard logging), simplified batch processing

Usage:
    python scripts/pdf_download.py --input <doi> --output <output_path>

Example:
    python scripts/pdf_download.py --input "10.48550/arXiv.2207.03928" --output results/paper.pdf
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Any, Union

# Essential paperscraper imports (required for functionality)
from paperscraper.pdf import save_pdf, load_api_keys
from lib.config import normalize_script_config

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "rate_limit_delay": 2.0,  # Delay between downloads in seconds
    "save_metadata": True,
    "output_format": "pdf"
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
def download_single_pdf(
    doi: str,
    output_path: str,
    api_keys: Optional[str] = None,
    save_metadata: bool = True
) -> Dict[str, Any]:
    """
    Download PDF for a single paper.
    Simplified from original examples/use_case_5_pdf_download.py
    """
    result = {
        'doi': doi,
        'status': 'success',
        'pdf_path': None,
        'xml_path': None,
        'json_path': None
    }

    try:
        paper_data = {'doi': doi}

        # Load API keys if provided
        keys = None
        if api_keys:
            keys = load_api_keys(api_keys)
            logging.info(f"Loaded API keys from {api_keys}")

        # Download PDF/XML
        save_pdf(
            paper_data,
            filepath=output_path,
            api_keys=keys,
            save_metadata=save_metadata
        )

        # Check what files were created
        base_path = Path(output_path)
        possible_extensions = ['.pdf', '.xml']

        for ext in possible_extensions:
            file_path = base_path.with_suffix(ext)
            if file_path.exists():
                if ext == '.pdf':
                    result['pdf_path'] = str(file_path)
                    logging.info(f"Downloaded PDF: {file_path}")
                elif ext == '.xml':
                    result['xml_path'] = str(file_path)
                    logging.info(f"Downloaded XML: {file_path}")

        # Check for metadata JSON
        if save_metadata:
            json_path = base_path.with_suffix('.json')
            if json_path.exists():
                result['json_path'] = str(json_path)
                logging.info(f"Saved metadata: {json_path}")

        # Check if any file was downloaded
        if not result['pdf_path'] and not result['xml_path']:
            result['status'] = 'no_content'
            logging.warning(f"No PDF or XML available for DOI: {doi}")

    except Exception as e:
        result['status'] = 'error'
        result['error'] = str(e)
        logging.error(f"Error downloading {doi}: {e}")

    return result

def process_batch_download(
    dois: List[str],
    output_dir: Path,
    api_keys: Optional[str] = None,
    delay: float = 2.0,
    save_metadata: bool = True
) -> List[Dict[str, Any]]:
    """Process a batch of DOIs for download."""
    results = []

    for i, doi in enumerate(dois, 1):
        logging.info(f"Processing {i}/{len(dois)}: {doi}")

        # Generate filename
        filename = doi.replace('/', '_').replace(':', '_').replace('.', '_')
        output_file = output_dir / filename

        # Download paper
        result = download_single_pdf(
            doi,
            str(output_file),
            api_keys,
            save_metadata
        )

        # Add processing info
        result['index'] = i
        result['total'] = len(dois)
        results.append(result)

        # Rate limiting (don't wait after the last request)
        if i < len(dois):
            time.sleep(delay)

    return results

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_pdf_download(
    input_data: Union[str, List[str]],
    output_path: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Main function for PDF download.

    Args:
        input_data: DOI string or list of DOIs
        output_path: Path to save output (file for single, directory for batch)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - result: Download results
            - output_file: Path to output file(s)
            - metadata: Execution metadata
            - summary: Download summary

    Example:
        >>> result = run_pdf_download("10.48550/arXiv.2207.03928", "paper.pdf")
        >>> print(result['summary']['status'])
    """
    # Setup
    config = {**DEFAULT_CONFIG, **normalize_script_config(config), **kwargs}

    try:
        if isinstance(input_data, str):
            # Single DOI download
            output_file = output_path or f"{input_data.replace('/', '_').replace(':', '_')}.pdf"
            output_file = Path(output_file)
            output_file.parent.mkdir(parents=True, exist_ok=True)

            result = download_single_pdf(
                input_data,
                str(output_file.with_suffix('')),  # Remove extension, save_pdf adds it
                api_keys=config.get('api_keys'),
                save_metadata=config.get('save_metadata', True)
            )

            summary = {
                "status": result['status'],
                "total_papers": 1,
                "successful": 1 if result['status'] == 'success' else 0,
                "failed": 1 if result['status'] == 'error' else 0,
                "no_content": 1 if result['status'] == 'no_content' else 0
            }

            return {
                "result": result,
                "output_file": result.get('pdf_path') or result.get('xml_path'),
                "metadata": {
                    "input_data": input_data,
                    "config": config
                },
                "summary": summary
            }

        else:
            # Batch download
            output_dir = Path(output_path) if output_path else Path("downloaded_papers")
            output_dir.mkdir(parents=True, exist_ok=True)

            results = process_batch_download(
                input_data,
                output_dir,
                api_keys=config.get('api_keys'),
                delay=config.get('rate_limit_delay', 2.0),
                save_metadata=config.get('save_metadata', True)
            )

            # Generate summary statistics
            successful = [r for r in results if r['status'] == 'success']
            failed = [r for r in results if r['status'] == 'error']
            no_content = [r for r in results if r['status'] == 'no_content']

            pdf_count = len([r for r in successful if r['pdf_path']])
            xml_count = len([r for r in successful if r['xml_path']])

            summary = {
                "status": "success" if successful else "error",
                "total_papers": len(results),
                "successful": len(successful),
                "failed": len(failed),
                "no_content": len(no_content),
                "pdf_count": pdf_count,
                "xml_count": xml_count
            }

            return {
                "result": results,
                "output_file": str(output_dir),
                "metadata": {
                    "input_data": input_data,
                    "config": config
                },
                "summary": summary
            }

    except Exception as e:
        logging.error(f"Error during PDF download: {e}")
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
                           help='DOI string or path to file with DOIs')
    input_group.add_argument('--doi',
                           help='Single DOI to download')

    parser.add_argument('--output', '-o',
                       help='Output file path for a single download')
    parser.add_argument('--output-dir',
                       help='Output directory for batch downloads')
    parser.add_argument('--result-file',
                       help='Internal path for the structured job result')
    parser.add_argument('--config', '-c',
                       help='Config file (JSON)')
    parser.add_argument('--api-keys',
                       help='Path to API keys file for publisher APIs')
    parser.add_argument('--no-metadata', action='store_true',
                       help="Don't save paper metadata as JSON")
    parser.add_argument('--delay', type=float, default=2.0,
                       help='Delay between downloads in seconds')
    parser.add_argument('--max-papers', type=int,
                       help='Maximum number of papers to download (for batch)')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose logging')

    args = parser.parse_args()

    if args.output and args.output_dir:
        parser.error('--output and --output-dir are mutually exclusive')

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
            # Load DOIs from file
            dois = []
            if input_path.suffix == '.json':
                with open(input_path) as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        dois = [item.get('doi') if isinstance(item, dict) else str(item)
                               for item in data if item]
                    else:
                        dois = [data.get('doi', str(data))]
            elif input_path.suffix == '.jsonl':
                with open(input_path) as f:
                    for line in f:
                        try:
                            item = json.loads(line.strip())
                            if isinstance(item, dict) and 'doi' in item:
                                dois.append(item['doi'])
                            elif isinstance(item, str):
                                dois.append(item)
                        except json.JSONDecodeError:
                            continue
            else:
                # Text file with one DOI per line
                with open(input_path) as f:
                    dois = [line.strip() for line in f if line.strip()]

            # Apply max papers limit
            if args.max_papers:
                dois = dois[:args.max_papers]

            # Remove None/empty DOIs
            dois = [doi for doi in dois if doi]

            if not dois:
                logging.error("No valid DOIs found in input file")
                return 1

            input_data = dois
            logging.info(f"Loaded {len(dois)} DOIs from {args.input}")
        else:
            # Support both a single DOI and the comma-separated form used by
            # the MCP submit_pdf_batch tool.
            input_data = [
                doi.strip() for doi in args.input.split(',') if doi.strip()
            ]
            if len(input_data) == 1 and not args.output_dir:
                input_data = input_data[0]
                logging.info(f"Using DOI: {input_data}")
            else:
                logging.info(f"Using DOI batch: {len(input_data)} entries")
    elif args.doi:
        input_data = args.doi
        logging.info(f"Using DOI: {args.doi}")

    if args.output_dir and isinstance(input_data, str):
        input_data = [input_data]
        logging.info("Using DOI batch: 1 entry")

    # Override config with CLI args
    cli_config = {}
    if args.api_keys:
        cli_config['api_keys'] = args.api_keys
    if args.no_metadata:
        cli_config['save_metadata'] = False
    if args.delay != 2.0:
        cli_config['rate_limit_delay'] = args.delay

    # Merge configs
    final_config = {**(config or {}), **cli_config}

    # Run download
    result = run_pdf_download(
        input_data=input_data,
        output_path=args.output_dir or args.output,
        config=final_config
    )

    if args.result_file:
        result_path = Path(args.result_file)
        result_path.parent.mkdir(parents=True, exist_ok=True)
        with open(result_path, 'w') as f:
            json.dump(result, f, indent=2)

    # Display results
    if result['summary']['status'] == 'success':
        if isinstance(result['result'], list):
            # Batch results
            logging.info(f"✅ Success: Processed {result['summary']['total_papers']} papers")
            logging.info(f"📄 PDFs downloaded: {result['summary']['pdf_count']}")
            logging.info(f"📝 XMLs downloaded: {result['summary']['xml_count']}")
            logging.info(f"❌ Failed: {result['summary']['failed']}")
            logging.info(f"⚠️  No content: {result['summary']['no_content']}")
        else:
            # Single result
            logging.info(f"✅ Success: Downloaded for DOI: {result['result']['doi']}")
            if result['result']['pdf_path']:
                logging.info(f"📄 PDF: {result['result']['pdf_path']}")
            if result['result']['xml_path']:
                logging.info(f"📝 XML: {result['result']['xml_path']}")
            if result['result']['json_path']:
                logging.info(f"📊 Metadata: {result['result']['json_path']}")

        if result.get('output_file'):
            logging.info(f"Files saved to: {result['output_file']}")
    else:
        logging.error(f"❌ Error: {result['summary'].get('error', 'Unknown error')}")
        return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())
