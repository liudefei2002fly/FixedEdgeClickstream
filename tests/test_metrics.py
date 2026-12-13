import math

import numpy as np
import pandas as pd
import pytest

from fixededgeclickstream import (
    decompose_entropy,
    entropy_from_probabilities,
    hhi_from_probabilities,
    pre_post_contrast,
    source_metrics,
    weighted_aggregate,
)


def test_uniform_two_destination_entropy_and_hhi():
    assert entropy_from_probabilities([0.5, 0.5]) == pytest.approx(math.log(2))
    assert hhi_from_probabilities([0.5, 0.5]) == pytest.approx(0.5)


def test_zero_probability_is_ignored():
    assert entropy_from_probabilities([1.0, 0.0]) == 0.0
    assert hhi_from_probabilities([1.0, 0.0]) == 1.0


def test_source_metrics_matches_closed_form():
    edges = pd.DataFrame({
        "prev": ["A", "A", "B", "B", "B"],
        "curr": ["X", "Y", "X", "Y", "Z"],
        "n": [5, 5, 7, 2, 1],
    })
    result = source_metrics(edges)
    assert result.loc["A", "entropy"] == pytest.approx(math.log(2))
    assert result.loc["A", "hhi"] == pytest.approx(0.5)
    assert result.loc["A", "degree"] == 2
    assert result.loc["A", "total"] == 10
    assert result.loc["B", "degree"] == 3
    assert result.loc["B", "total"] == 10


def test_custom_column_names():
    edges = pd.DataFrame({"origin": ["A", "A"], "target": ["X", "Y"], "weight": [1, 3]})
    result = source_metrics(edges, "origin", "target", "weight")
    expected = -0.25 * math.log(0.25) - 0.75 * math.log(0.75)
    assert result.loc["A", "entropy"] == pytest.approx(expected)


def test_weighted_aggregate_normalizes_weights():
    assert weighted_aggregate([2, 2], [1, 3]) == pytest.approx(2.0)


def test_decomposition_identity_and_zero_fill():
    result = decompose_entropy(
        weights=[0.5, 0.3, 0.2],
        entropies=[math.log(2), 0.0, 0.0],
        active=[True, False, True],
    )
    assert result["active_weight"] == pytest.approx(0.7)
    assert result["total_entropy"] == pytest.approx(0.5 * math.log(2))
    assert result["conditional_entropy"] == pytest.approx((0.5 / 0.7) * math.log(2))
    assert result["total_entropy"] == pytest.approx(
        result["active_weight"] * result["conditional_entropy"]
    )


def test_pre_post_contrast():
    values = np.log([1.0, 2.0, 3.0, 4.0])
    expected = np.mean(values[2:]) - np.mean(values[:2])
    assert pre_post_contrast(values) == pytest.approx(expected)


def test_negative_weights_are_rejected():
    with pytest.raises(ValueError):
        entropy_from_probabilities([-0.1, 1.1])


def test_source_metrics_ignores_zero_weight_edges():
    edges = pd.DataFrame({
        "prev": ["A", "A", "A"],
        "curr": ["X", "Y", "invisible"],
        "n": [5, 5, 0],
    })
    result = source_metrics(edges)
    assert result.loc["A", "entropy"] == pytest.approx(math.log(2))
    assert result.loc["A", "degree"] == 2


def test_source_metrics_rejects_non_finite_weights():
    edges = pd.DataFrame({"prev": ["A"], "curr": ["X"], "n": [float("nan")]})
    with pytest.raises(ValueError, match="finite and non-negative"):
        source_metrics(edges)


def test_decomposition_rejects_zero_total_weight():
    with pytest.raises(ValueError, match="sum of weights"):
        decompose_entropy([0, 0], [0, 0], [True, False])
