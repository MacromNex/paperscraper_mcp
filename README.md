# paperscraper MCP

**Literature search across PubMed, arXiv, and preprint servers with paperscraper via Docker**

An MCP (Model Context Protocol) server built on paperscraper for searching and retrieving scientific literature:
- Keyword (Boolean) search of PubMed, with optional date range
- arXiv search, with optional category filter
- bioRxiv, medRxiv, and chemRxiv search (from locally downloaded dumps)
- Citation counts via Semantic Scholar and journal impact factor lookup
- Single and batch PDF download

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/paperscraper_mcp:latest
claude mcp add paperscraper -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` ghcr.io/macromnex/paperscraper_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/paperscraper_mcp.git
cd paperscraper_mcp
docker build -t paperscraper_mcp:latest .
claude mcp add paperscraper -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` paperscraper_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.
No GPU, model weights or extra mounts are needed; the server queries PubMed, arXiv, Semantic Scholar and other public APIs (network access required).

**Requirements:**
- Docker
- Network access to PubMed, arXiv, and Semantic Scholar
- Claude Code installed
- Git (to clone the repository, Approach 2 only)

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `-v` — Mounts your project directory so the container can access your data

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'paperscraper' in the output
```

In Claude Code, you can now use all 12 paperscraper tools:
- `search_pubmed` — Search PubMed for papers using keyword-based Boolean queries
- `search_arxiv` — Search arXiv for preprints and research papers with keyword queries
- `search_biorxiv` — Search bioRxiv, medRxiv, and chemRxiv preprint servers using keyword queries
- `get_citations` — Retrieve citation counts for papers by DOI or title via the Semantic Scholar API
- `lookup_impact_factor` — Search for journal impact factors using fuzzy search and filtering
- `download_single_pdf` — Download a single PDF for a paper using its DOI
- `submit_pdf_batch` — Submit batch PDF download for multiple papers for background processing
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the results of a completed job
- `get_job_log` — Get log output from a running or completed job
- `cancel_job` — Cancel a running job
- `list_jobs` — List all submitted jobs

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local conda environment setup (alternative to Docker)
  - Standalone scripts (PubMed, arXiv, bioRxiv search, citations, PDF download, impact factors)
  - Full tool reference (sync, submit, and job management tools)
  - Worked examples, demo data, and configuration files
  - Gemini CLI setup and development notes

---

## Usage Examples

Once registered, you can use the paperscraper tools directly in Claude Code. Here are some common workflows:

### Example 1: PubMed Search

```
Can you use search_pubmed to find up to 20 papers matching "circRNA AND RNA-binding protein AND deep learning" and give me a table of titles, journals, and DOIs?
```

### Example 2: arXiv Search

```
Can you use search_arxiv to find up to 15 preprints on "RNA 3D structure prediction" and summarize the main approaches?
```

### Example 3: Date-Filtered Search Saved to File

```
Can you use search_pubmed to find papers on "mRNA vaccine AND codon optimization" published between 2022/01/01 and 2024/12/31, save the results to /path/to/results/mrna_codon.jsonl, and list the five most recent?
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**`submit_pdf_batch` jobs fail with "unrecognized arguments: --output_path"?**
- Known bug: the tool passes arguments the download script does not accept, so every batch job fails. Download papers one at a time with `download_single_pdf`

**`search_biorxiv` is very slow or times out?**
- On first use paperscraper downloads the full bioRxiv/medRxiv dumps, which is very large and slow. With `--rm` the download is lost when the container exits, so it repeats in every new session. Prefer `search_pubmed` or `search_arxiv` where possible

**Output files missing after the run?**
- Only the mounted project directory persists; use absolute output paths under the directory you ran `claude mcp add` from

---

## License

Based on [paperscraper](https://github.com/jannisborn/paperscraper), released under the MIT License (Copyright (c) 2020 PhosphorylatedRabbits).
