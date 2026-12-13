"""Reference analyses for the three-language Wikimedia panel.

These functions reproduce the released estimates. They are deliberately
separate from the generic metric helpers so users can reuse the latter without
importing the AI-Overviews research design.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

LANGS = ["itwiki", "frwiki", "dewiki"]
TREATED = ["itwiki", "dewiki"]
METRICS = [
    "baseline_entropy", "all_entropy", "baseline_degree",
    "all_degree", "baseline_hhi", "all_hhi",
]
BOOTSTRAP_MONTHS = [
    f"{year}-{month:02d}" for year in [2024, 2025] for month in [1, 2, 5, 6]
]


def panel_dir(root: str | Path, lang: str) -> Path:
    root = Path(root)
    return root / "data" / ("monthly_panel" if lang == "itwiki" else f"{lang}/monthly_panel")


def _output(root: str | Path, output_dir: str | Path | None, kind: str) -> Path:
    if output_dir is None:
        path = Path(root) / kind
    else:
        path = Path(output_dir) / kind
    path.mkdir(parents=True, exist_ok=True)
    return path


def run_event_study(root: str | Path, output_dir: str | Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Reproduce monthly year-on-year changes and exploratory DiD estimates."""
    frames = []
    for lang in LANGS:
        frame = pd.read_csv(panel_dir(root, lang) / "monthly_metrics.csv")
        frame["lang"] = lang
        frame["month"] = pd.PeriodIndex(frame.month, freq="M")
        frames.append(frame)
    data = pd.concat(frames, ignore_index=True)
    records, events = [], []
    for metric in METRICS:
        for lang in LANGS:
            frame = data[data.lang.eq(lang)].set_index("month")
            for month in range(1, 7):
                current = frame.loc[pd.Period(f"2025-{month:02d}"), metric]
                previous = frame.loc[pd.Period(f"2024-{month:02d}"), metric]
                events.append({
                    "metric": metric, "lang": lang, "month": month,
                    "log_yoy": np.log(current / previous),
                    "pct_yoy": 100 * (current / previous - 1),
                    "window": "post" if month >= 5 else ("pre" if month <= 2 else "excluded"),
                })
    event_frame = pd.DataFrame(events)
    for metric in METRICS:
        selected = event_frame[event_frame.metric.eq(metric) & event_frame.window.isin(["pre", "post"])]
        means = selected.groupby(["lang", "window"]).log_yoy.mean().unstack()
        means["change"] = means["post"] - means["pre"]
        for lang in TREATED:
            did = means.loc[lang, "change"] - means.loc["frwiki", "change"]
            records.append({
                "metric": metric,
                "treated": lang,
                "treated_pre_to_post_log": means.loc[lang, "change"],
                "control_pre_to_post_log": means.loc["frwiki", "change"],
                "did_log": did,
                "did_pct": 100 * np.expm1(did),
            })
    did_frame = pd.DataFrame(records)
    out = _output(root, output_dir, "results")
    event_frame.to_csv(out / "phase2_monthly_yoy.csv", index=False)
    did_frame.to_csv(out / "phase2_did.csv", index=False)
    return event_frame, did_frame


def _source_arrays(root: str | Path, lang: str, panel: str):
    directory = panel_dir(root, lang)
    metrics = pd.read_pickle(directory / "source_metrics_bootstrap.pkl")
    weights = pd.read_pickle(directory / "source_weights.pkl")
    weights = weights[weights.panel.eq(panel)].set_index("prev").weight
    selected = metrics[metrics.panel.eq(panel)]
    values = selected.pivot(index="prev", columns="month", values="entropy").reindex(
        index=weights.index, columns=BOOTSTRAP_MONTHS
    ).fillna(0)
    if not values.index.equals(weights.index) or values.isna().any().any():
        raise ValueError(f"Invalid source panel for {lang}/{panel}")
    return weights.to_numpy(float), values.to_numpy(float)


def _matrix_contrast(matrix: np.ndarray) -> np.ndarray:
    yoy = np.log(matrix[:, 4:] / matrix[:, :4])
    return yoy[:, 2:].mean(axis=1) - yoy[:, :2].mean(axis=1)


def run_source_bootstrap(
    root: str | Path,
    output_dir: str | Path | None = None,
    n_boot: int = 4000,
    chunk: int = 250,
    seed: int = 20261211,
) -> pd.DataFrame:
    """Run source-composition resampling with locked, language-specific seeds."""
    changes, observed = {}, {}
    for lang in LANGS:
        for panel in ["all", "baseline"]:
            weights, values = _source_arrays(root, lang, panel)
            n = len(weights)
            rng = np.random.default_rng(seed + LANGS.index(lang) * 100 + (panel == "baseline"))
            observed[(lang, panel)] = _matrix_contrast((weights[:, None] * values).sum(axis=0)[None, :])[0]
            boot = []
            for start in range(0, n_boot, chunk):
                size = min(chunk, n_boot - start)
                counts = rng.multinomial(n, np.full(n, 1 / n), size=size)
                denominator = counts @ weights
                means = (counts @ (weights[:, None] * values)) / denominator[:, None]
                boot.append(_matrix_contrast(means))
            changes[(lang, panel)] = np.concatenate(boot)
    rows = []
    for panel in ["all", "baseline"]:
        for lang in TREATED:
            did = changes[(lang, panel)] - changes[("frwiki", panel)]
            obs = observed[(lang, panel)] - observed[("frwiki", panel)]
            rows.append({
                "panel": panel, "treated": lang,
                "observed_log": obs, "observed_pct": 100 * np.expm1(obs),
                "boot_median_pct": 100 * np.expm1(np.median(did)),
                "boot_lo95_pct": 100 * np.expm1(np.quantile(did, 0.025)),
                "boot_hi95_pct": 100 * np.expm1(np.quantile(did, 0.975)),
                "share_did_ge_zero": np.mean(did >= 0), "n_boot": len(did),
            })
    result = pd.DataFrame(rows)
    out = _output(root, output_dir, "results")
    result.to_csv(out / "phase2_source_bootstrap.csv", index=False)
    return result


def run_decomposition(root: str | Path, output_dir: str | Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Reproduce the post-hoc algebraic entropy decomposition and its audit."""
    rows, aggregate = [], {}
    for lang in LANGS:
        directory = panel_dir(root, lang)
        metrics = pd.read_pickle(directory / "source_metrics_bootstrap.pkl")
        weights = pd.read_pickle(directory / "source_weights.pkl")
        weights = weights[weights.panel.eq("baseline")].set_index("prev").weight
        metrics = metrics[metrics.panel.eq("baseline")].copy()
        metrics["visible_total"] = metrics["baseline_total"]
        metrics = metrics.set_index(["prev", "month"])
        for month in BOOTSTRAP_MONTHS:
            current = metrics.xs(month, level="month").reindex(weights.index).fillna(0)
            active = current.visible_total > 0
            active_weight = float(weights[active].sum())
            total_entropy = float((weights * current.entropy).sum())
            conditional_entropy = total_entropy / active_weight
            aggregate[(lang, month)] = {
                "total_entropy": total_entropy,
                "active_weight": active_weight,
                "conditional_entropy": conditional_entropy,
            }
            rows.append({"lang": lang, "month": month, **aggregate[(lang, month)]})

    def contrast(lang: str, key: str) -> float:
        values = np.array([
            np.log(aggregate[(lang, f"2025-{month:02d}")][key] /
                   aggregate[(lang, f"2024-{month:02d}")][key])
            for month in [1, 2, 5, 6]
        ])
        return float(values[2:].mean() - values[:2].mean())

    result_rows = []
    for lang in TREATED:
        values = {
            key: contrast(lang, key) - contrast("frwiki", key)
            for key in ["active_weight", "conditional_entropy", "total_entropy"]
        }
        result_rows.append({
            "treated": lang,
            **{f"{key}_did_log": value for key, value in values.items()},
            "active_weight_did_pct": 100 * np.expm1(values["active_weight"]),
            "conditional_entropy_did_pct": 100 * np.expm1(values["conditional_entropy"]),
            "total_entropy_did_pct": 100 * np.expm1(values["total_entropy"]),
            "decomposition_error": values["active_weight"] + values["conditional_entropy"] - values["total_entropy"],
        })
    result = pd.DataFrame(result_rows)
    results_out = _output(root, output_dir, "results")
    audit_out = _output(root, output_dir, "audit")
    pd.DataFrame(rows).to_csv(results_out / "review_entropy_decomposition_monthly.csv", index=False)
    result.to_csv(results_out / "review_entropy_decomposition_did.csv", index=False)
    original = pd.read_csv(Path(root) / "results" / "phase2_did.csv")
    original = original[original.metric.eq("baseline_entropy")][["treated", "did_log"]]
    comparison = result.merge(original, on="treated", validate="one_to_one")
    max_total_difference = float(np.max(np.abs(comparison.total_entropy_did_log - comparison.did_log)))
    max_decomposition_error = float(np.max(np.abs(result.decomposition_error)))
    summary = {
        "status": "专家复核后的事后代数诊断，不新增主指标或稳健性门槛",
        "max_total_entropy_difference": max_total_difference,
        "max_decomposition_error": max_decomposition_error,
        "tolerance_match_1e-12": max(max_total_difference, max_decomposition_error) < 1e-12,
    }
    (audit_out / "decomposition_audit.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if not summary["tolerance_match_1e-12"]:
        raise AssertionError("Entropy decomposition exceeded the 1e-12 numerical tolerance.")
    return pd.DataFrame(rows), result, summary


def run_audit(
    root: str | Path,
    output_dir: str | Path | None = None,
    n_boot: int = 4000,
    chunk: int = 250,
    seed: int = 20261211,
) -> dict:
    """Independently recompute released DiD and bootstrap numerical outputs."""
    series = {}
    for lang in LANGS:
        frame = pd.read_csv(panel_dir(root, lang) / "monthly_metrics.csv").set_index("month")
        for metric in METRICS:
            values = np.array([
                np.log(frame.loc[f"2025-{month:02d}", metric] /
                       frame.loc[f"2024-{month:02d}", metric])
                for month in [1, 2, 5, 6]
            ])
            series[(lang, metric)] = values[2:].mean() - values[:2].mean()
    rows = []
    for metric in METRICS:
        for lang in TREATED:
            rows.append({
                "metric": metric, "treated": lang,
                "audit_did_log": series[(lang, metric)] - series[("frwiki", metric)],
            })
    audit = pd.DataFrame(rows)
    original = pd.read_csv(Path(root) / "results" / "phase2_did.csv")
    comparison = original.merge(audit, on=["metric", "treated"], validate="one_to_one")
    did_max_diff = float(np.max(np.abs(comparison.did_log - comparison.audit_did_log)))
    pct_max_diff = float(np.max(np.abs(comparison.did_pct - 100 * np.expm1(comparison.did_log))))

    changes, observed = {}, {}
    for lang in LANGS:
        for panel in ["all", "baseline"]:
            weights, values = _source_arrays(root, lang, panel)
            n = len(weights)
            rng = np.random.default_rng(seed + LANGS.index(lang) * 100 + (panel == "baseline"))
            observed[(lang, panel)] = _matrix_contrast((weights[:, None] * values).sum(axis=0)[None, :])[0]
            boot = []
            for start in range(0, n_boot, chunk):
                size = min(chunk, n_boot - start)
                counts = rng.multinomial(n, np.full(n, 1 / n), size=size)
                denominator = counts @ weights
                means = (counts @ (weights[:, None] * values)) / denominator[:, None]
                boot.append(_matrix_contrast(means))
            changes[(lang, panel)] = np.concatenate(boot)
    rows = []
    for panel in ["all", "baseline"]:
        for lang in TREATED:
            did = changes[(lang, panel)] - changes[("frwiki", panel)]
            obs = observed[(lang, panel)] - observed[("frwiki", panel)]
            rows.append({
                "panel": panel, "treated": lang,
                "observed_log": obs, "observed_pct": 100 * np.expm1(obs),
                "boot_median_pct": 100 * np.expm1(np.median(did)),
                "boot_lo95_pct": 100 * np.expm1(np.quantile(did, 0.025)),
                "boot_hi95_pct": 100 * np.expm1(np.quantile(did, 0.975)),
                "share_did_ge_zero": np.mean(did >= 0), "n_boot": len(did),
            })
    replicated = pd.DataFrame(rows)
    released = pd.read_csv(Path(root) / "results" / "phase2_source_bootstrap.csv")
    numeric = replicated.select_dtypes("number").columns
    bootstrap_max_diff = float(np.max(np.abs(
        replicated[numeric].to_numpy() - released[numeric].to_numpy()
    )))
    observed_comparison = replicated.merge(
        original.assign(panel=original.metric.map({
            "all_entropy": "all", "baseline_entropy": "baseline",
        })).dropna(subset=["panel"]),
        on=["panel", "treated"], suffixes=("_boot", "_aggregate"),
    )
    observed_max_diff = float(np.max(np.abs(observed_comparison.observed_log - observed_comparison.did_log)))
    out = _output(root, output_dir, "audit")
    replicated.to_csv(out / "source_bootstrap_replicated.csv", index=False)
    summary = {
        "did_rows": len(comparison),
        "did_max_abs_log_difference": did_max_diff,
        "did_tolerance_match_1e-12": did_max_diff < 1e-12,
        "pct_transform_max_abs_difference": pct_max_diff,
        "bootstrap_observed_max_abs_difference": observed_max_diff,
        "bootstrap_rows": len(replicated),
        "bootstrap_replicates": n_boot,
        "bootstrap_seed": seed,
        "bootstrap_max_abs_numeric_difference": bootstrap_max_diff,
        "bootstrap_tolerance_match_1e-12": bootstrap_max_diff < 1e-12,
        "interpretation": "数值一致仅验证代码与结果表，不构成跨语言因果识别。",
    }
    (out / "audit_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if not all([
        did_max_diff < 1e-12,
        bootstrap_max_diff < 1e-12,
        observed_max_diff < 1e-12,
    ]):
        raise AssertionError("Numerical audit exceeded the 1e-12 tolerance.")
    return summary
