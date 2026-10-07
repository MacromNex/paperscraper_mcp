"""
Shared library for MCP scripts.

This module contains common utilities extracted from the original use cases
to minimize code duplication across scripts.
"""

__version__ = "1.0.0"

from .io import *
from .utils import *
from .config import normalize_script_config
