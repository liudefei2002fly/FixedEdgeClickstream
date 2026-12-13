# Architecture

FixedEdgeClickstream separates reusable measurement from study-specific analysis.

## 1. Input layer

The generic API accepts a pandas DataFrame with one weighted source–destination edge per row. Column names are configurable. The reference Wikimedia pipeline expects gzip-compressed TSV files with `prev`, `curr`, `type`, and `n` fields and reads them in chunks of 200,000 rows.

## 2. Fixed-panel layer

Baseline sources are selected from the reference year. Persistent edges are defined by their baseline occurrence rule. Source weights are calculated once and then locked. Later months are allowed to lose sources or edges; missing entries are reintroduced through fixed-panel reindexing rather than silently removed.

## 3. Metric layer

For each source, the software computes:

- destination entropy in nats;
- HHI concentration;
- visible destination count;
- total visible weight.

The generic implementation is in `metrics.py`. The Wikimedia reference aggregation is in `analysis.py` and `pipeline/`.

## 4. Analysis layer

The reference analysis computes monthly year-on-year log changes, exploratory pre/post double differences, source-composition resampling, and the algebraic decomposition `M = A × H_A`. These functions reproduce the released three-language study and are not presented as a general causal inference engine.

## 5. Verification layer

Verification has three levels:

1. closed-form unit tests for metric correctness;
2. independent recomputation of released estimates;
3. SHA256 comparison of generated files with the released tables.

Numerical agreement verifies implementation consistency, not external validity or causal identification.
