"""FixedEdgeClickstream: reproducible fixed-panel navigation analysis."""

__version__ = "1.0.0"

from .metrics import (
    decompose_entropy,
    entropy_from_probabilities,
    hhi_from_probabilities,
    pre_post_contrast,
    sha256_file,
    source_metrics,
    weighted_aggregate,
)

__all__ = [
    "decompose_entropy",
    "entropy_from_probabilities",
    "hhi_from_probabilities",
    "pre_post_contrast",
    "sha256_file",
    "source_metrics",
    "weighted_aggregate",
]
