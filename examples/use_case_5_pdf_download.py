#!/usr/bin/env python3
"""
PDF and Full-Text Download

This script demonstrates how to download full-text PDFs and XMLs of research papers
using DOIs. It supports various sources including arXiv, bioRxiv, medRxiv, chemRxiv,
and publisher APIs (with proper authentication).

Usage:
    python use_case_5_pdf_download.py --doi "10.48550/arXiv.2207.03928" --output paper.pdf
    python use_case_5_pdf_download.py --batch examples/data/paper_dois.jsonl --output-dir papers/
    python use_case_5_pdf_download.py --doi "10.1038/s42256-023-00639-z" --api-keys api_keys.txt
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

from paperscraper.pdf import save_pdf, save_pdf_from_dump, load_api_keys
from loguru import logger


def download_single_pdf(doi: str, output_path: str, api_keys: Optional[str] = None,
                       save_metadata: bool = True) -> Dict[str, str]:
    """Download PDF for a single paper.

    Args:
        doi: DOI of the paper
        output_path: Path to save the PDF (without extension)
        api_keys: Path to API keys file or None
        save_metadata: Whether to save paper metadata as JSON

    Returns:
        Dictionary with download status and file paths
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
            logger.info(f"Loaded API keys from {api_keys}")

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
                    logger.success(f"Downloaded PDF: {file_path}")
                elif ext == '.xml':
                    result['xml_path'] = str(file_path)
                    logger.success(f"Downloaded XML: {file_path}")

        # Check for metadata JSON
        if save_metadata:
            json_path = base_path.with_suffix('.json')
            if json_path.exists():
                result['json_path'] = str(json_path)
                logger.info(f"Saved metadata: {json_path}")

        # Check if any file was downloaded
        if not result['pdf_path'] and not result['xml_path']:
            result['status'] = 'no_content'
            logger.warning(f"No PDF or XML available for DOI: {doi}")

    except Exception as e:
        result['status'] = 'error'
        result['error'] = str(e)
        logger.error(f"Error downloading {doi}: {e}")

    return result


def process_batch_dois(input_file: str, output_dir: str, api_keys: Optional[str] = None,
                      delay: float = 2.0, save_metadata: bool = True) -> List[Dict]:
    """Process a batch of DOIs from a file.

    Expected input format (JSONL):
    {"doi": "10.48550/arXiv.2207.03928"}
    {"doi": "10.1038/s42256-023-00639-z", "filename": "custom_name"}

    Args:
        input_file: Path to JSONL file with DOIs
        output_dir: Directory to save downloaded files
        api_keys: Path to API keys file
        delay: Delay between downloads in seconds
        save_metadata: Whether to save paper metadata

    Returns:
        List of download results
    """
    results = []
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Create progress log file
    progress_file = output_path / "download_progress.jsonl"

    with open(input_file, 'r') as f:
        lines = f.readlines()

    logger.info(f"Processing {len(lines)} DOIs from {input_file}")
    logger.info(f"Output directory: {output_path}")

    with open(progress_file, 'w') as progress_f:
        for i, line in enumerate(lines, 1):
            try:
                paper_info = json.loads(line.strip())
                doi = paper_info.get('doi')
                if not doi:
                    logger.error(f"Line {i} has no DOI")
                    continue

                logger.info(f"Processing {i}/{len(lines)}: {doi}")

                # Generate filename
                filename = paper_info.get('filename', doi.replace('/', '_').replace(':', '_'))
                output_file = output_path / filename

                # Download paper
                result = download_single_pdf(
                    doi,
                    str(output_file),
                    api_keys,
                    save_metadata
                )

                # Add processing info
                result['index'] = i
                result['total'] = len(lines)
                results.append(result)

                # Save progress immediately
                progress_f.write(json.dumps(result) + '\n')
                progress_f.flush()

                # Rate limiting
                if i < len(lines):
                    time.sleep(delay)

            except Exception as e:
                logger.error(f"Error processing line {i}: {e}")
                continue

    return results


def create_sample_dois_file(filepath: str):
    """Create a sample DOIs file for batch processing."""
    sample_dois = [
        {"doi": "10.48550/arXiv.2207.03928", "filename": "gt4sd_paper"},
        {"doi": "10.1038/s42256-023-00639-z", "filename": "regression_transformer"},
        {"doi": "10.26434/chemrxiv-2021-np7xj-v4", "filename": "kinases_paper"},
        {"doi": "10.1101/798496", "filename": "biorxiv_example"},
        {"doi": "10.7554/eLife.100173", "filename": "elife_example"}
    ]

    with open(filepath, 'w') as f:
        for paper in sample_dois:
            f.write(json.dumps(paper) + '\n')

    logger.info(f"Created sample DOIs file: {filepath}")


def create_api_keys_template(filepath: str):
    """Create an API keys template file."""
    template = """# API Keys for paperscraper PDF download
# Remove the # to uncomment and add your actual keys

# Wiley TDM API (free for academic users with institutional subscription)
# WILEY_TDM_API_TOKEN=your_wiley_token_here

# Elsevier TDM API (free for academic users with institutional subscription)
# ELSEVIER_TDM_API_KEY=your_elsevier_key_here

# AWS S3 access for bioRxiv (create in AWS/IAM with AmazonS3ReadOnlyAccess permission)
# AWS_ACCESS_KEY_ID=your_aws_access_key_here
# AWS_SECRET_ACCESS_KEY=your_aws_secret_key_here

# For more information, visit:
# - Wiley: https://onlinelibrary.wiley.com/library-info/resources/text-and-datamining
# - Elsevier: https://www.elsevier.com/about/policies-and-standards/text-and-data-mining
"""

    with open(filepath, 'w') as f:
        f.write(template)

    logger.info(f"Created API keys template: {filepath}")


def main():
    parser = argparse.ArgumentParser(description="Download PDFs and full-text of research papers")

    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--doi",
        type=str,
        help="DOI of the paper to download"
    )
    input_group.add_argument(
        "--batch",
        type=str,
        help="Path to JSONL file containing DOIs to process"
    )
    input_group.add_argument(
        "--from-search",
        type=str,
        help="Use search results JSONL file as input (extracts DOIs automatically)"
    )
    input_group.add_argument(
        "--create-sample-dois",
        type=str,
        help="Create sample DOIs file at specified path"
    )
    input_group.add_argument(
        "--create-api-template",
        type=str,
        help="Create API keys template file at specified path"
    )

    # Output options
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output file path (for single DOI) or directory (for batch)"
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="downloaded_papers",
        help="Output directory for batch downloads (default: downloaded_papers)"
    )

    # API configuration
    parser.add_argument(
        "--api-keys",
        type=str,
        help="Path to API keys file for publisher APIs"
    )

    # Download options
    parser.add_argument(
        "--no-metadata",
        action="store_true",
        help="Don't save paper metadata as JSON"
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=2.0,
        help="Delay between downloads in seconds (default: 2.0)"
    )

    # Filtering
    parser.add_argument(
        "--max-papers",
        type=int,
        help="Maximum number of papers to download (for batch processing)"
    )

    args = parser.parse_args()

    # Handle utility commands
    if args.create_sample_dois:
        create_sample_dois_file(args.create_sample_dois)
        return 0

    if args.create_api_template:
        create_api_keys_template(args.create_api_template)
        return 0

    logger.info("Starting PDF download...")

    try:
        if args.doi:
            # Single DOI download
            output_path = args.output or args.doi.replace('/', '_').replace(':', '_')

            result = download_single_pdf(
                args.doi,
                output_path,
                args.api_keys,
                not args.no_metadata
            )

            if result['status'] == 'success':
                logger.success("Download completed successfully!")
                if result['pdf_path']:
                    logger.info(f"PDF saved: {result['pdf_path']}")
                if result['xml_path']:
                    logger.info(f"XML saved: {result['xml_path']}")
                if result['json_path']:
                    logger.info(f"Metadata saved: {result['json_path']}")
            else:
                logger.error(f"Download failed: {result.get('error', 'No content available')}")
                return 1

        elif args.batch or args.from_search:
            # Batch processing
            input_file = args.batch or args.from_search
            output_dir = args.output or args.output_dir

            if not Path(input_file).exists():
                logger.error(f"Input file does not exist: {input_file}")
                return 1

            # Special handling for search results
            if args.from_search:
                # Extract DOIs from search results and create temporary batch file
                dois = []
                with open(input_file, 'r') as f:
                    for line in f:
                        try:
                            paper = json.loads(line)
                            if 'doi' in paper and paper['doi']:
                                dois.append({'doi': paper['doi']})
                        except:
                            continue

                # Apply max papers limit
                if args.max_papers:
                    dois = dois[:args.max_papers]

                # Create temporary file
                temp_file = Path(output_dir) / "temp_dois.jsonl"
                temp_file.parent.mkdir(parents=True, exist_ok=True)
                with open(temp_file, 'w') as f:
                    for doi_info in dois:
                        f.write(json.dumps(doi_info) + '\n')

                input_file = str(temp_file)
                logger.info(f"Extracted {len(dois)} DOIs from search results")

            results = process_batch_dois(
                input_file,
                output_dir,
                args.api_keys,
                args.delay,
                not args.no_metadata
            )

            # Clean up temporary file
            if args.from_search and temp_file.exists():
                temp_file.unlink()

            # Summary statistics
            successful = [r for r in results if r['status'] == 'success']
            failed = [r for r in results if r['status'] == 'error']
            no_content = [r for r in results if r['status'] == 'no_content']

            logger.success("Batch download completed!")
            logger.info(f"Total papers processed: {len(results)}")
            logger.info(f"Successfully downloaded: {len(successful)}")
            logger.info(f"No content available: {len(no_content)}")
            logger.info(f"Failed: {len(failed)}")

            if successful:
                pdf_count = len([r for r in successful if r['pdf_path']])
                xml_count = len([r for r in successful if r['xml_path']])
                logger.info(f"PDFs downloaded: {pdf_count}")
                logger.info(f"XMLs downloaded: {xml_count}")

            logger.success(f"Files saved in: {output_dir}")

    except KeyboardInterrupt:
        logger.info("Download interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Error during PDF download: {e}")
        return 1

    logger.success("PDF download completed successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())