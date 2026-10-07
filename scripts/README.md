# MCP Scripts

Clean, self-contained scripts extracted from use cases for MCP tool wrapping.

## Design Principles

1. **Minimal Dependencies**: Only essential packages imported
2. **Self-Contained**: Functions inlined where possible
3. **Configurable**: Parameters in config files, not hardcoded
4. **MCP-Ready**: Each script has a main function ready for MCP wrapping

## Scripts

| Script | Description | Repo Dependent | Config |
|--------|-------------|----------------|--------|
| `pubmed_search.py` | Search PubMed for academic papers | No | `configs/pubmed_search_config.json` |
| `arxiv_search.py` | Search arXiv for preprints | No | `configs/arxiv_search_config.json` |
| `biorxiv_search.py` | Search bioRxiv/medRxiv/chemRxiv | No | `configs/biorxiv_search_config.json` |
| `citation_retrieval.py` | Get citation counts for papers | No | `configs/citation_retrieval_config.json` |
| `pdf_download.py` | Download PDFs and full-text | No | `configs/pdf_download_config.json` |
| `impact_factor_lookup.py` | Look up journal impact factors | No | `configs/impact_factor_lookup_config.json` |

## Usage

### Basic Usage

```bash
# Activate environment (prefer mamba over conda)
mamba activate ./env  # or: conda activate ./env

# Run a script
python scripts/pubmed_search.py --input "COVID-19 machine learning" --output results/papers.jsonl

# With custom config
python scripts/pubmed_search.py --input "COVID-19" --config configs/custom.json --output results.jsonl
```

### Examples for Each Script

#### 1. PubMed Search
```bash
# Simple query
python scripts/pubmed_search.py --input "COVID-19 AND machine learning" --output results/covid_ml.jsonl

# With keywords file
python scripts/pubmed_search.py --input examples/data/covid_ai_keywords.json --output results/covid_ai.jsonl

# With date range
python scripts/pubmed_search.py --input "CRISPR" --start-date "2023-01-01" --end-date "2024-01-01" --max-papers 100 --output results/crispr_2023.jsonl
```

#### 2. arXiv Search
```bash
# Simple query
python scripts/arxiv_search.py --input "machine learning biology" --output results/ml_bio.jsonl

# With category filter
python scripts/arxiv_search.py --input "transformer" --category "cs.AI" --max-papers 20 --output results/transformers.jsonl

# With date range
python scripts/arxiv_search.py --input "protein folding" --start-date "2023-01-01" --category "q-bio" --output results/protein_2023.jsonl
```

#### 3. bioRxiv Search
```bash
# Download the selected dump first (full-history downloads can take hours)
python scripts/biorxiv_search.py --download-dumps --server biorxiv

# Search the local dump
python scripts/biorxiv_search.py --input "CRISPR gene editing" --server biorxiv --output results/crispr_biorxiv.jsonl

# Use sample keywords
python scripts/biorxiv_search.py --sample --server medrxiv --output results/medrxiv_sample.jsonl

# Download dumps only
python scripts/biorxiv_search.py --download-dumps
```

#### 4. Citation Retrieval
```bash
# Single DOI
python scripts/citation_retrieval.py --input "10.1038/s42256-023-00639-z" --output results/citations.json

# Single title
python scripts/citation_retrieval.py --input "Attention Is All You Need" --output results/attention_citations.json

# Batch from file
python scripts/citation_retrieval.py --input examples/data/papers_list.jsonl --output results/batch_citations.jsonl
```

#### 5. PDF Download
```bash
# Single DOI
python scripts/pdf_download.py --input "10.48550/arXiv.2207.03928" --output results/paper.pdf

# Batch download
python scripts/pdf_download.py --input examples/data/papers_list.jsonl --output-dir results/papers/

# With API keys for publishers
python scripts/pdf_download.py --input "10.1038/nature12373" --api-keys api_keys.txt --output results/nature_paper.pdf
```

#### 6. Impact Factor Lookup
```bash
# Single journal
python scripts/impact_factor_lookup.py --input "Nature" --output results/nature_if.json

# Fuzzy search
python scripts/impact_factor_lookup.py --input "machine learning" --threshold 60 --output results/ml_journals.json

# Batch from file
python scripts/impact_factor_lookup.py --input examples/data/journal_list.txt --output results/journal_ifs.json
```

## Shared Library

Common functions are in `scripts/lib/`:

### `lib/io.py`
- `load_json()` / `save_json()`: JSON file operations
- `load_jsonl()` / `save_jsonl()`: JSONL file operations
- `load_text_lines()`: Text file loading
- `load_config()`: Configuration loading
- `ensure_output_dir()`: Directory creation

### `lib/utils.py`
- `setup_logging()`: Consistent logging setup
- `is_doi()`: DOI validation
- `clean_filename()`: Filename sanitization
- `rate_limit()`: Rate limiting utility
- `merge_configs()`: Configuration merging
- `summarize_results()`: Results summary generation

## Configuration Files

Each script can use a configuration file in `configs/`:

```json
{
  "_description": "Configuration for script_name",
  "_source": "Extracted from examples/use_case_X.py",

  "search": {
    "max_papers": 50,
    "param1": "value1"
  },

  "output": {
    "format": "jsonl"
  }
}
```

## For MCP Wrapping (Step 6)

Each script exports a main function that can be wrapped:

```python
from scripts.pubmed_search import run_pubmed_search

# In MCP tool:
@mcp.tool()
def search_pubmed(query: str, output_file: str = None, max_papers: int = 50):
    return run_pubmed_search(query, output_file, {"max_papers": max_papers})
```

### Function Signatures

| Script | Main Function | Key Parameters |
|--------|---------------|----------------|
| `pubmed_search.py` | `run_pubmed_search(query, output_file, config, **kwargs)` | query, max_papers, start_date, end_date |
| `arxiv_search.py` | `run_arxiv_search(query, output_file, config, **kwargs)` | query, max_papers, category, backend |
| `biorxiv_search.py` | `run_biorxiv_search(keywords, server, output_file, config, **kwargs)` | keywords, server, download_dumps_if_missing |
| `citation_retrieval.py` | `run_citation_retrieval(input_data, output_file, config, **kwargs)` | input_data, rate_limit_delay |
| `pdf_download.py` | `run_pdf_download(input_data, output_path, config, **kwargs)` | input_data, api_keys, save_metadata |
| `impact_factor_lookup.py` | `run_impact_factor_lookup(input_data, output_file, config, **kwargs)` | input_data, threshold, min_impact, max_impact |

## Job Cleanup

`cleanup_jobs.py` defaults to a non-mutating dry-run. It only selects expired terminal jobs whose status is `completed`, `failed`, or `cancelled`, and it never follows symlinked job directories.

```bash
# Preview jobs older than 30 days
python scripts/cleanup_jobs.py --older-than-days 30 --dry-run

# Archive reviewed jobs with a manifest
python scripts/cleanup_jobs.py \
  --older-than-days 30 \
  --archive-dir "$HOME/paperscraper-job-archive" \
  --apply
```

Deletion additionally requires `--delete --apply`; neither is the default.

## Dependencies

All scripts require:
- **Python 3.11+**
- **paperscraper**: Core functionality (cannot be removed)
- **Standard library**: argparse, json, logging, pathlib, typing

Optional (automatically handled):
- **API keys file**: For PDF downloads from publishers
- **bioRxiv dumps**: Explicitly download with `--download-dumps --server <server>`

## Error Handling

All scripts include comprehensive error handling:
- **Network errors**: Graceful failure with informative messages
- **File errors**: Clear error messages for missing files
- **API errors**: Rate limiting and retry logic
- **Configuration errors**: Validation and helpful error messages

## Testing

Test each script with example data:

```bash
# Test with small dataset
python scripts/pubmed_search.py --input "COVID-19" --max-papers 5 --output test_results.jsonl

# Verify output
head test_results.jsonl
```

## Performance

- **PubMed/arXiv**: Fast (< 3s for 50 papers)
- **bioRxiv**: Requires an explicit local dump download; searches are fast once available
- **Citation retrieval**: Rate limited (1s delay between requests)
- **PDF download**: Rate limited (2s delay), depends on source availability
- **Impact factor**: Fast (< 2s for most queries)
