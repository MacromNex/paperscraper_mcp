# Paperscraper Use Cases and Examples

This directory contains standalone Python scripts demonstrating the core functionality of paperscraper for academic literature search and retrieval.

## Use Case Scripts

### 1. PubMed Search (`use_case_1_pubmed_search.py`)
Search PubMed database using Boolean queries with multiple keyword groups.

```bash
# Simple query
python use_case_1_pubmed_search.py --query "COVID-19 AND machine learning" --max-papers 50

# Using keyword file
python use_case_1_pubmed_search.py --keywords data/covid_ai_keywords.json --output results.jsonl

# Preview with sample data
python use_case_1_pubmed_search.py --sample --preview
```

### 2. arXiv Search (`use_case_2_arxiv_search.py`)
Search arXiv preprints with category filtering and flexible backends.

```bash
# Machine learning papers
python use_case_2_arxiv_search.py --ml-sample --category "cs.LG" --max-papers 100

# Biology + ML intersection
python use_case_2_arxiv_search.py --keywords data/ml_bio_keywords.json --category "q-bio"

# Local search (requires dump download first)
python use_case_2_arxiv_search.py --query "protein folding" --backend local
```

### 3. Preprint Servers (`use_case_3_biorxiv_search.py`)
Search bioRxiv, medRxiv, and chemRxiv preprint servers.

```bash
# Download all server dumps (required first step)
python use_case_3_biorxiv_search.py --download-dumps --dump-server all

# Search bioRxiv with sample keywords
python use_case_3_biorxiv_search.py --server biorxiv --sample

# Search medRxiv for COVID research
python use_case_3_biorxiv_search.py --server medrxiv --keywords data/covid_research.json
```

### 4. Citation Retrieval (`use_case_4_citation_retrieval.py`)
Get citation counts for papers using DOI or title.

```bash
# Single paper by DOI
python use_case_4_citation_retrieval.py --doi "10.1038/s42256-023-00639-z"

# Single paper by title
python use_case_4_citation_retrieval.py --title "Attention Is All You Need"

# Batch processing
python use_case_4_citation_retrieval.py --batch data/papers_list.jsonl --output citations.jsonl

# Create sample data
python use_case_4_citation_retrieval.py --create-sample sample_papers.jsonl
```

### 5. PDF Download (`use_case_5_pdf_download.py`)
Download full-text PDFs and XMLs from various sources.

```bash
# Download single PDF
python use_case_5_pdf_download.py --doi "10.48550/arXiv.2207.03928" --output paper.pdf

# Batch download with API keys
python use_case_5_pdf_download.py --batch data/sample_dois.jsonl --output-dir papers/ --api-keys api_keys.txt

# Create sample data and API template
python use_case_5_pdf_download.py --create-sample-dois sample_dois.jsonl
python use_case_5_pdf_download.py --create-api-template api_keys_template.txt
```

### 6. Impact Factor Search (`use_case_6_impact_factor.py`)
Search and filter journals by impact factor.

```bash
# Search specific journal
python use_case_6_impact_factor.py --journal "Nature" --return-all

# Fuzzy search with filtering
python use_case_6_impact_factor.py --search "machine learning" --threshold 80 --min-impact 5

# Batch processing
python use_case_6_impact_factor.py --batch data/journal_list.txt --output impact_factors.jsonl

# Create sample journal list
python use_case_6_impact_factor.py --create-sample sample_journals.txt
```

## Demo Data Files

### `data/covid_ai_keywords.json`
Keywords for COVID-19 + AI + Medical Imaging research:
```json
[
  ["COVID-19", "SARS-CoV-2", "coronavirus", "pandemic"],
  ["artificial intelligence", "machine learning", "deep learning", "neural network"],
  ["medical imaging", "radiology", "CT scan", "X-ray", "MRI"]
]
```

### `data/ml_bio_keywords.json`
Keywords for Machine Learning + Biology intersection:
```json
[
  ["machine learning", "deep learning", "artificial intelligence", "neural network"],
  ["biology", "bioinformatics", "computational biology", "systems biology"],
  ["protein", "gene", "genomics", "proteomics", "transcriptomics"],
  ["structure", "prediction", "modeling", "simulation"]
]
```

### `data/covid_research.json`
Keywords for COVID-19 research (preprint servers):
```json
[
  ["COVID-19", "SARS-CoV-2", "coronavirus", "pandemic"],
  ["vaccine", "vaccination", "immunization", "mRNA"],
  ["treatment", "therapy", "antiviral", "drug"],
  ["clinical trial", "efficacy", "safety"]
]
```

### `data/papers_list.jsonl`
Sample papers for citation analysis (JSONL format):
```json
{"doi": "10.1038/s42256-023-00639-z", "title": "Regression Transformer enables concurrent sequence regression and generation for molecular language modelling"}
{"title": "Attention Is All You Need"}
{"doi": "10.1038/nature14539", "title": "Human-level control through deep reinforcement learning"}
```

### `data/journal_list.txt`
Sample journal names for impact factor lookup (one per line):
```
Nature
Science
Cell
Nature Communications
PLOS ONE
```

## Quick Start Guide

1. **Environment Setup** (from project root):
   ```bash
   mamba activate ./env
   cd examples/
   ```

2. **Test Citation Retrieval** (verified working):
   ```bash
   python use_case_4_citation_retrieval.py --doi "10.1038/s42256-023-00639-z" --verbose
   ```

3. **Test Impact Factor Search** (verified working):
   ```bash
   python use_case_6_impact_factor.py --search "nature" --threshold 80 --top-n 5
   ```

4. **For Preprint Search**, first download dumps:
   ```bash
   python use_case_3_biorxiv_search.py --download-dumps --dump-server biorxiv
   # Repeat for medrxiv/chemrxiv as needed.
   # This takes time: chemRxiv ~30min, medRxiv ~1h, bioRxiv up to 6h
   ```

## Common Parameters

All scripts support these common patterns:

- `--output`, `-o`: Output file path
- `--max-papers`, `-n`: Limit number of results
- `--preview`: Show parameters without executing (where applicable)
- `--verbose`, `-v`: Detailed output (where applicable)
- `--help`, `-h`: Show full usage information

## Rate Limiting and API Keys

- **Citation retrieval**: Built-in rate limiting, set `SS_API_KEY` for higher throughput
- **PDF download**: Supports publisher API keys for enhanced access
- **All searches**: Respectful rate limiting implemented

## Error Handling

All scripts include comprehensive error handling for:
- Network connectivity issues
- API rate limiting
- File I/O errors
- Invalid input formats
- Missing dependencies

Run any script with `--help` for detailed usage information and examples.
