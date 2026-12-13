# FixedEdgeClickstream

FixedEdgeClickstream is an open-source Python toolkit for reproducible analysis of weighted navigation clickstreams. It computes source-level destination entropy, Herfindahl–Hirschman concentration, visible destination counts, fixed-panel aggregates, source-composition resampling, algebraic entropy decomposition, and independent numerical audits.

The package was developed for a three-language Wikimedia Clickstream study, but its core metric functions are domain-independent and can be applied to any weighted source–destination table.

## Why fixed panels?

Public clickstreams often apply disclosure thresholds. When traffic changes, weak edges can disappear from the published file even if their underlying destination probabilities are unchanged. Comparing only sources or edges that remain visible can therefore create survivor bias. FixedEdgeClickstream lets researchers define sources, edges and weights from a baseline period, keep those definitions fixed, and allow edges to disappear during subsequent measurement.

The software reports numerical consistency; it does **not** turn aggregate navigation data into evidence about individual curiosity, learning, or causal AI exposure.

## Features

- Generic per-source entropy, HHI, degree and click totals.
- Fixed-source and fixed-edge panel construction with chunked reading.
- Baseline-derived fixed weights with explicit zero filling for missing sources.
- Monthly year-on-year contrasts and configurable reference analyses.
- Seeded source-composition bootstrap.
- Algebraic decomposition `M = A × H_A` into active weight and conditional entropy.
- Independent DiD/bootstrap audits with a `1e-12` floating-point tolerance.
- Command-line interface and Python API.

## Requirements

- Python 3.10 or later
- NumPy 1.26 or later
- pandas 2.1 or later
- pytest 8.0 or later for development tests

The reference analysis has been tested with Python 3.12. The package supports Linux, macOS and Windows. Raw Wikimedia downloads additionally require `curl`, `gzip` and a Bash-compatible shell.

## Installation

From the repository root:

```bash
python -m pip install -e .
```

For development:

```bash
python -m pip install -e ".[dev]"
pytest
```

Without installation:

```bash
PYTHONPATH=src python -m fixededgeclickstream --help
```

On Windows PowerShell, set `$env:PYTHONPATH="src"` before running the module.

## Quick start: generic weighted edges

The input CSV contains one weighted edge per row. Default column names are `prev`, `curr`, and `n`; custom names are supported.

```bash
fixededgeclickstream metrics examples/minimal_edges.csv examples/source_metrics.csv
```

Equivalent Python API:

```python
import pandas as pd
from fixededgeclickstream import source_metrics

edges = pd.read_csv("examples/minimal_edges.csv")
metrics = source_metrics(edges, source_col="prev", destination_col="curr", weight_col="n")
print(metrics)
```

Entropy uses natural logarithms (nats). A source with two equally weighted destinations has entropy `ln(2)` and HHI `0.5`.

## Reproduce the released three-language analysis

The full reproduction archive contains processed monthly panels, source-level inputs, fixed weights and released result tables. Raw Wikimedia gzip files are intentionally excluded and can be downloaded separately.

After extracting that archive, run:

```bash
fixededgeclickstream analyze --root /path/to/reproduction --output-dir /tmp/fec-check
fixededgeclickstream bootstrap --root /path/to/reproduction --output-dir /tmp/fec-check
fixededgeclickstream decompose --root /path/to/reproduction --output-dir /tmp/fec-check
fixededgeclickstream audit --root /path/to/reproduction --output-dir /tmp/fec-check
```

Or run all stages:

```bash
fixededgeclickstream reproduce --root /path/to/reproduction --output-dir /tmp/fec-check
```

`--output-dir` prevents the software from overwriting released tables. The full audit uses 4,000 bootstrap replicates and seed `20261211`. For a quick smoke test, use `--boot 100`, but do not compare that run with the released bootstrap table.

## Raw-data pipeline

The low-memory reference builders are in `src/fixededgeclickstream/pipeline/`. They read gzip files in chunks of 200,000 rows, construct baseline sources and persistent edges from 2024, and process monthly files through June 2025.

The original workflow is documented in `docs/REPRODUCE_ORIGINAL.md`. The download helper is in `scripts/download_primary.sh`.

## Repository layout

```text
src/fixededgeclickstream/     Installable package and CLI
src/fixededgeclickstream/pipeline/  Low-memory reference builders
examples/                     Minimal runnable input
tests/                        Unit and CLI tests
docs/                         Architecture, validation and reproduction guides
scripts/                      Raw-data download helper
README.md                     Installation and user guide
LICENSE.txt                   MIT license
CITATION.cff                  Software citation metadata
pyproject.toml                Package configuration
```

## Interpretation boundaries

- Source-composition intervals are not cross-language causal confidence intervals.
- Monthly clickstream rows are aggregate transitions, not complete individual sessions.
- A language edition is not a national market.
- A fixed-edge estimand is not interchangeable with an all-visible-edge estimand.
- Zero filling preserves the fixed-panel estimand but combines navigation and source-disappearance mechanisms.
- The entropy decomposition is a post-hoc measurement diagnostic, not a new significance test.

## Support and contributing

Please use the GitHub issue tracker after the repository is published. Bugs should include the command, input schema, software version, operating system, and a minimal reproducible example. Pull requests should include tests for changed behavior.

## License

MIT License. See `LICENSE.txt`.

## Citation

Liu, D. (2026). *FixedEdgeClickstream: Reproducible fixed-panel navigation analysis for weighted clickstreams* (Version 1.0.0) [Computer software]. MIT License. Source code: https://github.com/liudefei2002fly/FixedEdgeClickstream. An archived Zenodo DOI can be added to `CITATION.cff` when this release is archived.
