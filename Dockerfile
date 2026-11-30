FROM condaforge/miniforge3:24.11.3-2

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# API-only server (PubMed/arXiv/bioRxiv/Semantic Scholar via paperscraper).
# The job manager uses `mamba run -p /app/env`.
RUN mamba create -y -p /app/env python=3.11 pip && mamba clean -afy
ARG PAPERSCRAPER_COMMIT=eece7a7ffd3d51b4596d0af10e97abad5b41f6e7
RUN /app/env/bin/pip install --no-cache-dir \
      "setuptools<70" importlib-metadata \
      "paperscraper @ git+https://github.com/jannisborn/paperscraper@${PAPERSCRAPER_COMMIT}" \
      fastmcp==3.4.0 loguru click pandas numpy tqdm
# paperscraper keeps bioRxiv/medRxiv dumps inside its package dir; make it writable for --user
RUN D=$(/app/env/bin/python -c "import importlib.util, os; print(os.path.join(os.path.dirname(importlib.util.find_spec('paperscraper').origin), 'server_dumps'))") \
    && mkdir -p "$D" && chmod a+rwx "$D"

COPY --chmod=a+rX src/ ./src/
COPY --chmod=a+rX scripts/ ./scripts/
COPY --chmod=a+rX configs/ ./configs/
COPY --chmod=a+rX examples/ ./examples/

# arxiv_search.py writes temp_arxiv_results.jsonl into the cwd (/app), so /app must be writable
RUN mkdir -p /app/jobs /app/results /app/tmp \
    && chmod a+rwx /app /app/jobs /app/results /app/tmp

ENV HOME=/tmp \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib \
    PATH=/app/env/bin:$PATH
ENTRYPOINT []
CMD ["/app/env/bin/python", "src/server.py"]
