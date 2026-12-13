from pathlib import Path

import pandas as pd

from fixededgeclickstream.cli import main


def test_metrics_cli(tmp_path):
    source = Path(__file__).parents[1] / "examples" / "minimal_edges.csv"
    target = tmp_path / "metrics.csv"
    assert main(["metrics", str(source), str(target)]) == 0
    result = pd.read_csv(target).set_index("prev")
    assert list(result.columns) == ["entropy", "hhi", "degree", "total"]
    assert len(result) == 2
