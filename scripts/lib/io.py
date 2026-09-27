"""Shared I/O functions for MCP scripts.

These are extracted and simplified from repo code to minimize dependencies.
"""
import json
import logging
from pathlib import Path
from typing import Union, Any, List, Dict


def load_json(file_path: Union[str, Path]) -> dict:
    """Load JSON file."""
    with open(file_path) as f:
        return json.load(f)


def save_json(data: dict, file_path: Union[str, Path]) -> None:
    """Save data to JSON file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)


def load_jsonl(file_path: Union[str, Path]) -> List[dict]:
    """Load JSONL (JSON Lines) file."""
    results = []
    with open(file_path) as f:
        for line in f:
            if line.strip():
                results.append(json.loads(line.strip()))
    return results


def save_jsonl(data: List[dict], file_path: Union[str, Path]) -> None:
    """Save data to JSONL file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        for item in data:
            f.write(json.dumps(item) + '\n')


def load_text_lines(file_path: Union[str, Path]) -> List[str]:
    """Load text file and return non-empty lines."""
    with open(file_path) as f:
        return [line.strip() for line in f if line.strip()]


def save_text_lines(lines: List[str], file_path: Union[str, Path]) -> None:
    """Save lines to text file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, 'w') as f:
        for line in lines:
            f.write(line + '\n')


def load_config(file_path: Union[str, Path]) -> dict:
    """Load configuration file (JSON format)."""
    config_path = Path(file_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    return load_json(config_path)


def ensure_output_dir(file_path: Union[str, Path]) -> Path:
    """Ensure output directory exists and return Path object."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    return file_path


def get_file_stats(file_path: Union[str, Path]) -> Dict[str, Any]:
    """Get file statistics."""
    file_path = Path(file_path)
    if not file_path.exists():
        return {"exists": False}

    stat = file_path.stat()
    return {
        "exists": True,
        "size": stat.st_size,
        "size_mb": round(stat.st_size / 1024 / 1024, 2),
        "modified": stat.st_mtime
    }