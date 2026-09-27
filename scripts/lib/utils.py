"""General utilities for MCP scripts.

These are extracted and simplified from the original examples to avoid duplication.
"""
import logging
import re
import time
from typing import Dict, List, Optional, Any, Union
from pathlib import Path


def setup_logging(verbose: bool = False, name: Optional[str] = None) -> logging.Logger:
    """Setup standard logging with consistent format across all scripts."""
    logger = logging.getLogger(name) if name else logging.getLogger()

    # Clear any existing handlers
    logger.handlers = []

    level = logging.DEBUG if verbose else logging.INFO
    logger.setLevel(level)

    # Console handler
    handler = logging.StreamHandler()
    handler.setLevel(level)

    # Format similar to loguru
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


def is_doi(identifier: str) -> bool:
    """Check if identifier looks like a DOI."""
    if not isinstance(identifier, str):
        return False
    return identifier.startswith('10.') and '/' in identifier


def clean_filename(filename: str) -> str:
    """Clean filename by replacing invalid characters."""
    # Replace invalid characters with underscores
    cleaned = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Replace multiple consecutive underscores with single underscore
    cleaned = re.sub(r'_+', '_', cleaned)
    # Remove leading/trailing underscores and dots
    cleaned = cleaned.strip('_.')
    # Limit length
    if len(cleaned) > 200:
        cleaned = cleaned[:200]
    return cleaned


def create_filename_from_doi(doi: str) -> str:
    """Create a valid filename from a DOI."""
    return clean_filename(doi.replace('/', '_').replace(':', '_').replace('.', '_'))


def rate_limit(delay_seconds: float = 1.0) -> None:
    """Simple rate limiting delay."""
    if delay_seconds > 0:
        time.sleep(delay_seconds)


def merge_configs(base_config: dict, override_config: Optional[dict] = None, **kwargs) -> dict:
    """Merge configuration dictionaries with CLI overrides."""
    config = base_config.copy()

    if override_config:
        config.update(override_config)

    if kwargs:
        config.update(kwargs)

    return config


def validate_server(server: str, supported_servers: List[str]) -> bool:
    """Validate server selection."""
    return server.lower() in [s.lower() for s in supported_servers]


def extract_dois_from_papers(papers: List[Dict[str, Any]]) -> List[str]:
    """Extract DOI list from paper objects."""
    dois = []
    for paper in papers:
        if isinstance(paper, dict) and 'doi' in paper and paper['doi']:
            dois.append(paper['doi'])
        elif isinstance(paper, str):
            dois.append(paper)
    return [doi for doi in dois if doi and is_doi(doi)]


def summarize_results(results: List[Dict[str, Any]], status_field: str = 'status') -> Dict[str, Any]:
    """Generate summary statistics from results."""
    if not results:
        return {"total": 0}

    successful = [r for r in results if r.get(status_field) == 'success']
    failed = [r for r in results if r.get(status_field) == 'error']
    other_statuses = [r for r in results if r.get(status_field) not in ['success', 'error']]

    summary = {
        "total": len(results),
        "successful": len(successful),
        "failed": len(failed),
        "other": len(other_statuses)
    }

    # Add specific counts for other statuses
    if other_statuses:
        status_counts = {}
        for result in other_statuses:
            status = result.get(status_field, 'unknown')
            status_counts[status] = status_counts.get(status, 0) + 1
        summary["status_breakdown"] = status_counts

    return summary


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format."""
    if size_bytes == 0:
        return "0 B"

    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1

    return f"{size_bytes:.1f} {size_names[i]}"


def truncate_string(text: str, max_length: int = 80, suffix: str = "...") -> str:
    """Truncate string to maximum length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def parse_file_input(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Parse input file and determine its type and contents."""
    file_path = Path(file_path)

    result = {
        "exists": file_path.exists(),
        "path": str(file_path),
        "type": None,
        "data": None,
        "count": 0
    }

    if not result["exists"]:
        return result

    suffix = file_path.suffix.lower()

    try:
        if suffix == '.json':
            from .io import load_json
            data = load_json(file_path)
            result.update({
                "type": "json",
                "data": data,
                "count": len(data) if isinstance(data, list) else 1
            })
        elif suffix == '.jsonl':
            from .io import load_jsonl
            data = load_jsonl(file_path)
            result.update({
                "type": "jsonl",
                "data": data,
                "count": len(data)
            })
        elif suffix in ['.txt', '.text']:
            from .io import load_text_lines
            data = load_text_lines(file_path)
            result.update({
                "type": "text",
                "data": data,
                "count": len(data)
            })
        else:
            # Try to read as text
            with open(file_path) as f:
                lines = [line.strip() for line in f if line.strip()]
            result.update({
                "type": "text",
                "data": lines,
                "count": len(lines)
            })
    except Exception as e:
        result["error"] = str(e)

    return result


def create_progress_callback(total: int, logger: Optional[logging.Logger] = None):
    """Create a progress callback function for long-running operations."""
    def progress(current: int, message: str = ""):
        percent = (current / total * 100) if total > 0 else 0
        progress_msg = f"Progress: {current}/{total} ({percent:.1f}%)"
        if message:
            progress_msg += f" - {message}"

        if logger:
            logger.info(progress_msg)
        else:
            print(progress_msg)

    return progress