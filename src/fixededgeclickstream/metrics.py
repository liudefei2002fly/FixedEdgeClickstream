"""Core, domain-independent navigation metrics.

All entropy values use natural logarithms (nats). Functions accept ordinary
pandas objects and do not depend on Wikipedia-specific column names.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


def entropy_from_probabilities(probabilities: Iterable[float]) -> float:
    """Return Shannon entropy in nats, ignoring zero probabilities."""
    p = np.asarray(list(probabilities), dtype=float)
    if np.any(p < 0) or not np.isfinite(p).all():
        raise ValueError("Probabilities must be finite and non-negative.")
    total = float(p.sum())
    if total <= 0:
        return 0.0
    p = p[p > 0] / total
    return float(-np.sum(p * np.log(p)))


def hhi_from_probabilities(probabilities: Iterable[float]) -> float:
    """Return the Herfindahl-Hirschman concentration index."""
    p = np.asarray(list(probabilities), dtype=float)
    if np.any(p < 0) or not np.isfinite(p).all():
        raise ValueError("Probabilities must be finite and non-negative.")
    total = float(p.sum())
    if total <= 0:
        return 0.0
    p = p / total
    return float(np.sum(p * p))


def source_metrics(
    edges: pd.DataFrame,
    source_col: str = "prev",
    destination_col: str = "curr",
    weight_col: str = "n",
) -> pd.DataFrame:
    """Compute per-source entropy, HHI, visible degree and total weight.

    Each row represents one weighted source-destination edge. Rows with a
    non-positive total source weight are excluded. No missing source is added;
    callers can reindex to a fixed source panel and fill missing values with
    zero when that is part of their estimand.
    """
    required = {source_col, destination_col, weight_col}
    missing = required.difference(edges.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    d = edges[[source_col, destination_col, weight_col]].copy()
    d[weight_col] = pd.to_numeric(d[weight_col], errors="raise")
    if not np.isfinite(d[weight_col]).all() or (d[weight_col] < 0).any():
        raise ValueError("Edge weights must be finite and non-negative.")
    total = d.groupby(source_col)[weight_col].sum().rename("total")
    d = d.join(total, on=source_col)
    d = d[(d.total > 0) & (d[weight_col] > 0)].copy()
    if d.empty:
        return pd.DataFrame(columns=["entropy", "hhi", "degree", "total"])
    p = d[weight_col] / d.total
    d["plogp"] = p * np.log(p)
    d["p2"] = p * p
    result = d.groupby(source_col).agg(
        entropy=("plogp", lambda x: float(-x.sum())),
        hhi=("p2", "sum"),
        degree=(destination_col, "size"),
        total=("total", "first"),
    )
    result.index.name = source_col
    return result


def weighted_aggregate(weights: Iterable[float], values: Iterable[float]) -> float:
    """Aggregate values using weights normalized internally."""
    w = np.asarray(list(weights), dtype=float)
    x = np.asarray(list(values), dtype=float)
    if w.shape != x.shape:
        raise ValueError("Weights and values must have the same shape.")
    if np.any(w < 0) or not np.isfinite(w).all() or not np.isfinite(x).all():
        raise ValueError("Weights and values must be finite; weights non-negative.")
    if float(w.sum()) <= 0:
        raise ValueError("The sum of weights must be positive.")
    return float(np.sum(w * x) / np.sum(w))


def decompose_entropy(
    weights: Iterable[float],
    entropies: Iterable[float],
    active: Iterable[bool],
) -> dict[str, float]:
    """Decompose total entropy into active weight and conditional entropy.

    M = A * H_A, where A is the normalized weight assigned to sources with at
    least one visible edge and H_A is their renormalized conditional entropy.
    """
    w = np.asarray(list(weights), dtype=float)
    h = np.asarray(list(entropies), dtype=float)
    a = np.asarray(list(active), dtype=bool)
    if not (w.shape == h.shape == a.shape):
        raise ValueError("weights, entropies and active must have equal shapes.")
    if np.any(w < 0) or not np.isfinite(w).all() or not np.isfinite(h).all():
        raise ValueError("Invalid weights or entropies.")
    if float(w.sum()) <= 0:
        raise ValueError("The sum of weights must be positive.")
    w = w / w.sum()
    active_weight = float(w[a].sum())
    total_entropy = float(np.sum(w * h))
    conditional_entropy = total_entropy / active_weight if active_weight else 0.0
    return {
        "total_entropy": total_entropy,
        "active_weight": active_weight,
        "conditional_entropy": conditional_entropy,
    }


def pre_post_contrast(log_year_on_year: Iterable[float]) -> float:
    """Mean May-June log YoY minus mean January-February log YoY.

    Input order is January, February, May, June. This helper is intentionally
    generic; production code supplies its own month labels and exclusions.
    """
    values = np.asarray(list(log_year_on_year), dtype=float)
    if values.shape != (4,):
        raise ValueError("Expected four values ordered Jan, Feb, May, Jun.")
    return float(values[2:].mean() - values[:2].mean())


def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """Return a streaming SHA256 digest for a file."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()
