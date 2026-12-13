"""Command-line interface for FixedEdgeClickstream."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from .analysis import run_audit, run_decomposition, run_event_study, run_source_bootstrap
from .metrics import source_metrics


def _add_root(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", required=True, help="Project root containing data/ and results/.")
    parser.add_argument("--output-dir", help="Write generated outputs here instead of modifying --root.")
    parser.add_argument("--boot", type=int, default=4000, help="Bootstrap replicates (default: 4000).")
    parser.add_argument("--seed", type=int, default=20261211, help="Locked random seed.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fixededgeclickstream",
        description="Reproducible fixed-panel navigation metrics for weighted clickstreams.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    metrics = sub.add_parser("metrics", help="Compute per-source entropy, HHI, degree and total weight.")
    metrics.add_argument("input", help="CSV containing one weighted source-destination edge per row.")
    metrics.add_argument("output", help="Destination CSV.")
    metrics.add_argument("--source-col", default="prev")
    metrics.add_argument("--destination-col", default="curr")
    metrics.add_argument("--weight-col", default="n")

    for name, help_text in [
        ("analyze", "Reproduce monthly YoY and exploratory DiD tables."),
        ("bootstrap", "Run source-composition resampling."),
        ("decompose", "Run the algebraic entropy decomposition."),
        ("audit", "Independently verify released numerical outputs."),
        ("reproduce", "Run analysis, bootstrap, decomposition and audit."),
    ]:
        _add_root(sub.add_parser(name, help=help_text))
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "metrics":
        edges = pd.read_csv(args.input)
        result = source_metrics(
            edges, source_col=args.source_col,
            destination_col=args.destination_col, weight_col=args.weight_col,
        )
        result.to_csv(args.output)
        print(f"Wrote {len(result)} source rows to {args.output}")
        return 0

    root = Path(args.root).resolve()
    output_dir = Path(args.output_dir).resolve() if args.output_dir else None
    if args.command in {"analyze", "reproduce"}:
        _, did = run_event_study(root, output_dir)
        print(f"DiD rows: {len(did)}")
    if args.command in {"bootstrap", "reproduce"}:
        boot = run_source_bootstrap(root, output_dir, n_boot=args.boot, seed=args.seed)
        print(f"Bootstrap rows: {len(boot)}; replicates: {args.boot}")
    if args.command in {"decompose", "reproduce"}:
        _, _, summary = run_decomposition(root, output_dir)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.command in {"audit", "reproduce"}:
        summary = run_audit(root, output_dir, n_boot=args.boot, seed=args.seed)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
