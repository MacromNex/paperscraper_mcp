# paperscraper MCP

> A comprehensive Model Context Protocol (MCP) server for academic paper research and literature retrieval. Provides unified access to PubMed, arXiv, bioRxiv, medRxiv, chemRxiv, and other scientific databases with both synchronous and asynchronous APIs.

## Table of Contents
- [Overview](#overview)
- [Installation](#installation)
- [Local Usage (Scripts)](#local-usage-scripts)
- [MCP Server Installation](#mcp-server-installation)
- [Using with Claude Code](#using-with-claude-code)
- [Using with Gemini CLI](#using-with-gemini-cli)
- [Available Tools](#available-tools)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)

## Overview

The paperscraper MCP enables researchers, students, and academics to search, retrieve, and analyze scientific literature from major databases through a unified interface. It combines the power of PubMed, arXiv, bioRxiv, and other academic sources with modern AI assistants.

### Features
- **🔍 Multi-Database Search**: Query PubMed, arXiv, bioRxiv/medRxiv/chemRxiv simultaneously
- **📊 Citation Analysis**: Retrieve citation counts and impact metrics via Semantic Scholar
- **📄 PDF Downloads**: Single and batch PDF collection with intelligent rate limiting
- **📈 Impact Factor Lookup**: Journal impact factor search with fuzzy matching
- **⚡ Fast Operations**: Synchronous API for immediate results (<10 seconds)
- **🚀 Long-Running Tasks**: Asynchronous submit API for batch processing (>10 minutes)
- **📱 Job Management**: Track progress, view logs, cancel operations
- **🔧 Highly Configurable**: Flexible configuration files for all operations

### Directory Structure
```
./
├── README.md               # This file
├── env/                    # Conda environment
├── src/
│   └── server.py           # MCP server
├── scripts/
│   ├── pubmed_search.py    # PubMed literature search
│   ├── arxiv_search.py     # arXiv preprint search
│   ├── biorxiv_search.py   # bioRxiv/medRxiv/chemRxiv search
│   ├── citation_retrieval.py # Citation count retrieval
│   ├── pdf_download.py     # PDF and full-text download
│   ├── impact_factor_lookup.py # Journal impact factor lookup
│   └── lib/                # Shared utilities
├── examples/
│   └── data/               # Demo data
├── configs/                # Configuration files
├── jobs/                   # Job execution directory
└── repo/                   # Original paperscraper repository
```

---

## Installation

### Prerequisites
- Conda or Mamba (mamba recommended for faster installation)
- Python 3.11+ (verified with 3.11.17)
- Network access for database queries and API calls

### Create Environment
Use `quick_setup.sh` or the manual workflow below. `requirements.txt` is the source of truth for the verified environment; `reports/step3_environment.md` is a historical snapshot.

```bash
# Navigate to the MCP directory
cd "$(git rev-parse --show-toplevel)"

# Clone the pinned upstream paperscraper source (repo/ is gitignored)
mkdir -p repo
git clone --branch v0.3.3 --depth 1 \
  https://github.com/jannisborn/paperscraper.git repo/paperscraper

# Create conda environment (use mamba if available)
mamba create -p ./env python=3.11 pip -y
# or: conda create -p ./env python=3.11 pip -y

# Activate environment
mamba activate ./env
# or: conda activate ./env

# Install Dependencies
./env/bin/pip install -r requirements.txt

# FastMCP is pinned to 3.4.0 for the verified CLI and tool APIs.
```

---

## Local Usage (Scripts)

You can use the scripts directly without MCP for local processing.

### Available Scripts

| Script | Description | Example |
|--------|-------------|---------|
| `scripts/pubmed_search.py` | Search PubMed for academic papers using Boolean queries | See below |
| `scripts/arxiv_search.py` | Search arXiv for preprints with category filtering | See below |
| `scripts/biorxiv_search.py` | Search bioRxiv/medRxiv/chemRxiv preprint servers | See below |
| `scripts/citation_retrieval.py` | Retrieve citation counts via Semantic Scholar API | See below |
| `scripts/pdf_download.py` | Download PDFs and full-text from various sources | See below |
| `scripts/impact_factor_lookup.py` | Look up journal impact factors with fuzzy search | See below |

### Script Examples

#### PubMed Search

```bash
# Activate environment
mamba activate ./env

# Basic search
python scripts/pubmed_search.py --input "COVID-19 AND machine learning" --output results/pubmed.jsonl

# Advanced search with date filtering
python scripts/pubmed_search.py \
  --input "CRISPR gene editing" \
  --max-papers 50 \
  --start-date "2023-01-01" \
  --end-date "2024-12-31" \
  --output results/crispr_papers.jsonl
```

**Parameters:**
- `--input, -i`: Search query string (required)
- `--output, -o`: Output JSONL file path (default: auto-generated)
- `--max-papers, -n`: Maximum papers to retrieve (default: 50)
- `--start-date`: Start date filter (YYYY-MM-DD) (optional)
- `--end-date`: End date filter (YYYY-MM-DD) (optional)

#### arXiv Search

```bash
# Search with category filter
python scripts/arxiv_search.py \
  --input "machine learning" \
  --category "cs.LG" \
  --max-papers 30 \
  --output results/arxiv_ml.jsonl

# AI category search
python scripts/arxiv_search.py \
  --input "neural networks" \
  --category "cs.AI" \
  --output results/arxiv_ai.jsonl
```

**Parameters:**
- `--input, -i`: Search query string (required)
- `--category, -c`: arXiv category filter (e.g., cs.AI, cs.LG, q-bio) (optional)
- `--max-papers, -n`: Maximum papers to retrieve (default: 50)
- `--output, -o`: Output JSONL file path (optional)

#### bioRxiv Search

```bash
# Search bioRxiv
python scripts/biorxiv_search.py \
  --input "CRISPR" \
  --server "biorxiv" \
  --max-papers 25 \
  --output results/biorxiv_crispr.jsonl

# Search medRxiv for medical research
python scripts/biorxiv_search.py \
  --input "cancer immunotherapy" \
  --server "medrxiv" \
  --output results/medrxiv_immunotherapy.jsonl
```

**Parameters:**
- `--input, -i`: Search keywords (required)
- `--server, -s`: Preprint server ("biorxiv", "medrxiv", "chemrxiv") (default: biorxiv)
- `--max-papers, -n`: Maximum papers to retrieve (default: 50)
- `--output, -o`: Output JSONL file path (optional)

> **Preprint dumps required:** bioRxiv/medRxiv/chemRxiv searches use local dumps.
> Download the selected server first with `python scripts/biorxiv_search.py
> --download-dumps --server biorxiv`. Full-history downloads can take from
> roughly 30 minutes (chemRxiv) to 6 hours (bioRxiv) and require sufficient disk space.

#### Citation Retrieval

```bash
# Get citations by DOI
python scripts/citation_retrieval.py \
  --input "10.1038/s42256-023-00639-z" \
  --output results/citation_data.json

# Get citations by title
python scripts/citation_retrieval.py \
  --input "Attention Is All You Need" \
  --output results/transformer_citations.json
```

**Parameters:**
- `--input, -i`: DOI or paper title (required)
- `--output, -o`: Output JSON file path (optional)

#### PDF Download

```bash
# Download single PDF
python scripts/pdf_download.py \
  --input "10.1371/journal.pone.0000308" \
  --output downloaded_papers/plos_example.pdf

# Batch download from the verified open-access fixture
python scripts/pdf_download.py \
  --input examples/data/open_access_papers.jsonl \
  --output-dir downloaded_papers/ \
  --max-papers 2
```

**Parameters:**
- `--input, -i`: Single DOI or JSONL file with DOIs (required)
- `--output, -o`: Output file path for single PDF (optional)
- `--output-dir`: Output directory for batch downloads (default: downloaded_papers/)
- `--api-keys`: API keys configuration file (optional)

#### Impact Factor Lookup

```bash
# Look up single journal
python scripts/impact_factor_lookup.py \
  --input "Nature" \
  --threshold 90 \
  --output results/nature_if.json

# Search with fuzzy matching
python scripts/impact_factor_lookup.py \
  --input "Nature Communications" \
  --threshold 85 \
  --output results/naturecomms_if.json
```

**Parameters:**
- `--input, -i`: Journal name (required)
- `--threshold, -t`: Fuzzy search threshold 0-100 (default: 80)
- `--output, -o`: Output JSON file path (optional)

---

## MCP Server Installation

### Option 1: Claude Code CLI (Recommended)

```bash
# Install MCP server for Claude Code
claude mcp add paperscraper -- "$(pwd)/env/bin/python" "$(pwd)/src/server.py"

# Verify installation
claude mcp list | grep paperscraper
```

### Option 2: Configure via project `.mcp.json`

Claude Code does not read `mcpServers` from `~/.claude/settings.json`. Add the
entry to `.mcp.json` at the repository root, then approve the server once in
Claude Code:

```json
{
  "mcpServers": {
    "paperscraper": {
      "command": "/path/to/paperscraper_mcp/env/bin/python",
      "args": ["/path/to/paperscraper_mcp/src/server.py"]
    }
  }
}
```

---

## Using with Claude Code

After installing the MCP server, you can use it directly in Claude Code.

### Quick Start

```bash
# Start Claude Code
claude
```

### Example Prompts

#### Tool Discovery
```
What tools are available from paperscraper?
```

#### Basic Literature Search
```
Use search_pubmed with query "CRISPR gene editing" and max_papers 10
```

#### Citation Analysis
```
Use get_citations with paper_identifier "10.1038/nature12373"
```

#### Impact Factor Lookup
```
Use lookup_impact_factor with journal_name "Nature Communications" and threshold 85
```

#### Multi-Database Research
```
Search for papers about "COVID-19 vaccines":
1. Use search_pubmed for peer-reviewed papers
2. Use search_biorxiv for recent preprints
3. Compare the findings and publication dates
```

#### Long-Running Tasks (Submit API)
```
Submit a batch PDF download for these DOIs:
["10.1038/nature12373", "10.1126/science.1234567", "10.1056/NEJMoa2117128"]

Then check the job status and monitor progress.
```

#### Batch Processing with File References
```
Process the papers listed in @examples/data/papers_list.jsonl:
1. Get citation counts for each paper
2. Look up impact factors for their journals
3. Download PDFs for the top-cited papers
```

### Using @ References

In Claude Code, use `@` to reference files and directories:

| Reference | Description |
|-----------|-------------|
| `@examples/data/covid_ai_keywords.json` | Reference keyword configuration |
| `@examples/data/papers_list.jsonl` | Reference paper list for batch processing |
| `@configs/pubmed_search_config.json` | Reference configuration file |
| `@results/` | Reference output directory |

---

## Using with Gemini CLI

### Configuration

Add to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "paperscraper": {
      "command": "/path/to/paperscraper_mcp/env/bin/python",
      "args": ["/path/to/paperscraper_mcp/src/server.py"]
    }
  }
}
```

### Example Prompts

```bash
# Start Gemini CLI
gemini

# Example prompts (same as Claude Code)
> What tools are available from paperscraper?
> Use search_pubmed with query "machine learning drug discovery" and max_papers 20
> Submit batch PDF download for ["10.1038/nature12373", "10.1126/science.1234567"]
```

---

## Available Tools

### Quick Operations (Sync API)

These tools return results immediately (< 10 minutes):

| Tool | Description | Parameters |
|------|-------------|------------|
| `search_pubmed` | Search PubMed database for academic papers | `query`, `max_papers`, `output_file`, `start_date`, `end_date` |
| `search_arxiv` | Search arXiv for preprints | `query`, `max_papers`, `category`, `output_file` |
| `search_biorxiv` | Search bioRxiv/medRxiv/chemRxiv preprints | `keywords`, `server`, `max_papers`, `output_file` |
| `get_citations` | Get citation counts via Semantic Scholar | `paper_identifier`, `output_file` |
| `lookup_impact_factor` | Look up journal impact factors | `journal_name`, `threshold`, `output_file` |
| `download_single_pdf` | Download single PDF by DOI | `doi`, `output_file`, `api_keys_file` |

### Long-Running Tasks (Submit API)

These tools return a job_id for tracking (> 10 minutes):

| Tool | Description | Parameters |
|------|-------------|------------|
| `submit_pdf_batch` | Batch PDF download with rate limiting | `doi_list`, `output_dir`, `api_keys_file`, `job_name` |

### Job Management Tools

| Tool | Description |
|------|-------------|
| `get_job_status` | Check job progress and current status |
| `get_job_result` | Get results when job completed successfully |
| `get_job_log` | View execution logs with tail support |
| `cancel_job` | Cancel currently running job |
| `list_jobs` | List all jobs with optional status filter |

---

## Examples

### Example 1: COVID-19 Research Discovery

**Goal:** Find recent COVID-19 research across multiple databases

**Using Scripts:**
```bash
# Search PubMed for peer-reviewed papers
python scripts/pubmed_search.py \
  --input "COVID-19 AND vaccine" \
  --start-date "2023-01-01" \
  --max-papers 30 \
  --output results/covid_pubmed.jsonl

# Search bioRxiv for recent preprints
python scripts/biorxiv_search.py \
  --input "COVID-19 vaccine" \
  --server "medrxiv" \
  --max-papers 20 \
  --output results/covid_medrxiv.jsonl
```

**Using MCP (in Claude Code):**
```
Research COVID-19 vaccines:
1. Use search_pubmed with query "COVID-19 AND vaccine" and max_papers 30
2. Use search_biorxiv with keywords "COVID-19 vaccine" and server "medrxiv"
3. Compare the publication dates and identify emerging trends
```

**Expected Output:**
- Combined dataset of peer-reviewed and preprint papers
- Publication timeline analysis
- Key research themes and methodology trends

### Example 2: Citation Impact Analysis

**Goal:** Analyze citation impact of machine learning papers

**Using Scripts:**
```bash
# Get citations for a key paper
python scripts/citation_retrieval.py \
  --input "10.1038/s42256-023-00639-z" \
  --output results/ml_paper_citations.json

# Look up journal impact factor
python scripts/impact_factor_lookup.py \
  --input "Nature Machine Intelligence" \
  --threshold 90 \
  --output results/journal_impact.json
```

**Using MCP (in Claude Code):**
```
Analyze the impact of DOI "10.1038/s42256-023-00639-z":
1. Use get_citations to get citation count and metrics
2. Use lookup_impact_factor for journal "Nature Machine Intelligence"
3. Provide an impact assessment based on both metrics
```

**Expected Output:**
- Citation count and trends
- Journal impact factor and ranking
- Comprehensive impact assessment

### Example 3: Batch Processing

**Goal:** Process multiple papers efficiently

**Using Scripts:**
```bash
# Create a list of DOIs first, then process
for doi in "10.1038/nature12373" "10.1126/science.1234567" "10.1056/NEJMoa2117128"; do
  python scripts/citation_retrieval.py --input "$doi" --output "results/citation_${doi//\//_}.json"
done
```

**Using MCP (in Claude Code):**
```
Submit batch processing for these DOIs:
["10.1371/journal.pone.0000308", "10.1371/journal.pone.0280000"]

1. Use submit_pdf_batch to download all PDFs
2. Monitor progress with get_job_status 
3. Get results when completed
```

**Expected Output:**
- Batch job submitted with job_id
- Progress monitoring capabilities
- Downloaded PDFs in organized directory structure

---

## Demo Data

The `examples/data/` directory contains sample data for testing:

| File | Description | Use With |
|------|-------------|----------|
| `covid_ai_keywords.json` | COVID-19 + AI keyword groups | PubMed, arXiv search |
| `ml_bio_keywords.json` | Machine Learning + Biology keywords | All search tools |
| `covid_research.json` | COVID-19 research keywords | bioRxiv search |
| `papers_list.jsonl` | Sample papers with DOIs and titles | Citation retrieval, PDF download |
| `open_access_papers.jsonl` | Verified open-access DOIs used by the PDF examples | PDF download |
| `journal_list.txt` | Sample journal names | Impact factor lookup |

---

## Configuration Files

The `configs/` directory contains configuration templates:

| Config | Description | Parameters |
|--------|-------------|------------|
| `pubmed_search_config.json` | PubMed search defaults | max_papers, fields, sample_keywords |
| `arxiv_search_config.json` | arXiv search settings | max_papers, backend, categories |
| `biorxiv_search_config.json` | bioRxiv search settings | servers, download_dumps_if_missing |
| `citation_retrieval_config.json` | Citation lookup settings | rate_limiting, sample_papers |
| `pdf_download_config.json` | PDF download settings | rate_limit_delay, api_keys_template |
| `impact_factor_lookup_config.json` | Impact factor settings | threshold, filtering |

### Config Example

```json
{
  "_description": "Configuration for PubMed literature search",
  "search": {
    "max_papers": 50,
    "fields": ["title", "abstract", "authors", "journal", "doi", "date"]
  },
  "output": {
    "format": "jsonl",
    "include_metadata": true
  },
  "sample_keywords": [
    ["COVID-19", "SARS-CoV-2", "coronavirus"],
    ["artificial intelligence", "machine learning", "deep learning"],
    ["medical imaging", "radiology", "CT scan", "X-ray"]
  ]
}
```

---

## Troubleshooting

### Environment Issues

**Problem:** Environment not found
```bash
# Recreate environment
mamba create -p ./env python=3.11 -y
./env/bin/pip install -r requirements.txt
```

**Problem:** Import errors
```bash
# Verify installation
python -c "from src.server import mcp"
python -c "import paperscraper; print('paperscraper available')"
```

**Problem:** pkg_resources import error
```bash
# Fix setuptools version
pip install "setuptools<70" importlib-metadata
```

### MCP Issues

**Problem:** Server not found in Claude Code
```bash
# Check MCP registration
claude mcp list

# Re-add if needed
claude mcp remove paperscraper
claude mcp add paperscraper -- "$(pwd)/env/bin/python" "$(pwd)/src/server.py"
```

**Problem:** Tools not working
```bash
# Test server directly
python -c "
from src.server import mcp
print('MCP server loaded successfully')
"
```

**Problem:** Network timeouts
```bash
# Check network connectivity
curl -I https://api.semanticscholar.org/
curl -I https://eutils.ncbi.nlm.nih.gov/entrez/

# Increase timeout in configs if needed
```

### Job Issues

**Problem:** Job stuck in pending
```bash
# Check job directory
ls -la jobs/

# View job log
cat jobs/<job_id>/job.log
```

**Problem:** Job failed
```
Use get_job_log with job_id "<job_id>" and tail 100 to see error details
```

**Problem:** Out of disk space
```bash
# Check available space
df -h jobs/

# Preview eligible completed/failed/cancelled jobs older than 30 days
./env/bin/python scripts/cleanup_jobs.py \
  --older-than-days 30 \
  --dry-run

# Archive reviewed jobs instead of deleting them
./env/bin/python scripts/cleanup_jobs.py \
  --older-than-days 30 \
  --archive-dir "$HOME/paperscraper-job-archive" \
  --apply

# Permanent deletion requires an additional explicit --delete flag
./env/bin/python scripts/cleanup_jobs.py \
  --older-than-days 30 \
  --delete \
  --apply
```

### Performance Issues

**Problem:** Slow search responses
```bash
# Check network latency
ping api.semanticscholar.org
ping eutils.ncbi.nlm.nih.gov

# Reduce max_papers parameter
# Use local caching where possible
```

**Problem:** Rate limiting errors
```bash
# Increase delays in configs
# Use submit API for batch operations
# Monitor API usage patterns
```

---

## Development

### Running Tests

```bash
# Activate environment
mamba activate ./env

# Run integration tests
python tests/run_integration_tests.py

# Run real-world scenarios
python tests/real_world_scenarios.py
```

### Starting Dev Server

```bash
# Run MCP server in dev mode
fastmcp dev inspector src/server.py

# Test with inspector
fastmcp inspect src/server.py
```

### Adding New Tools

1. Create a new script in `scripts/` following existing patterns
2. Add the tool function to `src/server.py`
3. Choose sync or submit API based on expected runtime
4. Update configuration files in `configs/`
5. Test with example data

---

## License

MIT License - see original paperscraper repository for details

## Credits

Based on [paperscraper](https://github.com/jannisborn/paperscraper) by Jannis Born and Matteo Manica
