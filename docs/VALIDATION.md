# Validation report

## Automated tests

The repository includes twelve unit/CLI tests covering:

- closed-form entropy and HHI;
- zero-probability handling;
- per-source aggregation;
- configurable column names;
- weight normalization;
- the entropy decomposition identity;
- pre/post contrast ordering;
- invalid negative weights;
- zero-weight edge handling in per-source metrics;
- rejection of non-finite edge weights;
- rejection of zero total weight in entropy decomposition;
- the command-line metrics workflow.

Run with:

```bash
python -m pip install -e ".[dev]"
pytest
```

Current result: **12 passed**.

## Original-result regression

The package was run against the released three-language reproduction archive with 4,000 bootstrap replicates and seed `20261211`.

- DiD rows independently rebuilt: 12.
- Maximum absolute DiD log difference: `9.974659986866641e-17`.
- Maximum absolute bootstrap numeric difference: `8.673617379884035e-17`.
- Maximum total-entropy decomposition difference: `1.1384122811097797e-16`.
- Maximum algebraic decomposition error: `1.7911019889460533e-16`.
- All tolerance checks at `1e-12`: passed.
- Eight generated result/audit files compared with the released files: **byte-identical**.

See `original_regression.json` for file-level SHA256 pairs.

## Interpretation

These checks establish computational reproducibility. They do not validate AI exposure, cross-language causal identification, individual-level exploration, or statistical equivalence.
