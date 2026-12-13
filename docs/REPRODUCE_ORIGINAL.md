# Reproduce the original Wikimedia analysis

## Data boundaries

The reference study uses Italian, French and German Wikimedia Clickstream files for all months of 2024 and January–June 2025. The 54 original gzip files are not bundled in the software repository. The processed reproduction archive is distributed separately.

Wikimedia Clickstream publishes monthly aggregate `(prev, curr, type, n)` rows. Source–destination pairs with `n < 10` are not published. These rows are not complete individual sessions.

## Quick verification with the processed archive

```bash
fixededgeclickstream reproduce \
  --root /path/to/reproduction \
  --output-dir /tmp/fixededge-check
```

The output directory is separate from the released archive, allowing byte-level comparisons without overwriting source tables.

## Rebuild from raw files

Download the raw data with `scripts/download_primary.sh`. The reference build uses the public mirror and verifies each gzip file. Official Wikimedia URLs follow:

```text
https://dumps.wikimedia.org/other/clickstream/YYYY-MM/clickstream-LANG-YYYY-MM.tsv.gz
```

The reference builder scripts are in `src/fixededgeclickstream/pipeline/`. Set `EPI_ROOT` to the project root and `LANG` to the language edition. Run one language at a time to limit memory use.

```bash
export EPI_ROOT=/path/to/project
export LANG=itwiki
python src/fixededgeclickstream/pipeline/build_panel_lowmem.py
python src/fixededgeclickstream/pipeline/source_bootstrap.py
```

Repeat with `frwiki` and `dewiki`. Then run `fixededgeclickstream reproduce`.

## Baseline definitions in the reference study

- Sources are fixed using 2024 only.
- Persistent edges are those visible in at least nine baseline months.
- Weights are fixed from baseline clicks.
- Sources and edges may disappear in later months.
- Sources without visible fixed edges contribute zero to the fixed-panel entropy estimand.

Changing these definitions changes the estimand and should be reported as a new analysis, not as an exact reproduction.
