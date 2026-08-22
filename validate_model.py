#!/usr/bin/env python3
"""Validate exported model scores without silently manufacturing evidence.

The input must contain one row per evaluation sample and a complete ``ewi``
score for every row. Conflict-derived predictors are not safe validation
evidence when they are calculated from the same event used as the label; see
docs/validation.md for the required temporal holdout design.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

try:
    import numpy as np
    import pandas as pd
except ImportError as error:  # pragma: no cover - depends on local environment
    print(
        "Missing validation dependencies. Install them with "
        "`python3 -m pip install -r requirements.txt`.",
        file=sys.stderr,
    )
    raise SystemExit(3) from error


REQUIRED_COLUMNS = {"conflict_occurred", "ewi"}
OPTIONAL_COMPONENTS = {
    "cattle_convergence": "Cattle Convergence",
    "conflict_risk": "Conflict Risk",
    "resource_stress": "Resource Stress",
    "access_constraints": "Access Constraints",
    "water_score": "Water Score",
    "forage_score": "Forage Score",
}
PRIORITY_LABELS = {1: "CRITICAL", 2: "HIGH ALERT", 3: "WATCH", 4: "STABLE"}


class ValidationError(ValueError):
    """Raised when a dataset is not suitable for the requested analysis."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("validation_dataset_full.csv"))
    parser.add_argument("--output-dir", type=Path, default=Path("."))
    parser.add_argument("--time-column", default=None)
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="Drop rows missing EWI for exploratory diagnostics; never use for a benchmark.",
    )
    parser.add_argument("--no-plot", action="store_true")
    return parser.parse_args()


def load_dataset(path: Path, allow_incomplete: bool) -> pd.DataFrame:
    if not path.exists():
        raise ValidationError(f"Input file does not exist: {path}")

    df = pd.read_csv(path)
    missing_columns = sorted(REQUIRED_COLUMNS - set(df.columns))
    if missing_columns:
        raise ValidationError("Missing required column(s): " + ", ".join(missing_columns))
    if df.empty:
        raise ValidationError("The input dataset is empty.")

    labels = pd.to_numeric(df["conflict_occurred"], errors="coerce")
    if labels.isna().any() or not labels.isin([0, 1]).all():
        raise ValidationError("conflict_occurred must contain only 0/1 labels.")
    df["conflict_occurred"] = labels.astype(int)
    df["ewi"] = pd.to_numeric(df["ewi"], errors="coerce")

    missing_ewi = int(df["ewi"].isna().sum())
    if missing_ewi:
        message = (
            f"EWI is missing for {missing_ewi}/{len(df)} rows. "
            "The validator will not impute scores because that changes the evidence."
        )
        if not allow_incomplete:
            raise ValidationError(message)
        print(f"WARNING: {message}")
        df = df.dropna(subset=["ewi"]).copy()

    if df["ewi"].isna().any() or not df["ewi"].between(0, 1).all():
        raise ValidationError("All EWI values must be numeric and in the range 0-1.")
    if df["conflict_occurred"].nunique() < 2:
        raise ValidationError(
            "The usable rows contain only one outcome class; ROC-AUC and a confusion matrix are undefined."
        )
    return df


def bootstrap_auc(labels: np.ndarray, scores: np.ndarray, iterations: int = 2000, seed: int = 42) -> tuple[float, float]:
    """Return a percentile 95% bootstrap interval for ROC-AUC."""
    from sklearn.metrics import roc_auc_score

    rng = np.random.default_rng(seed)
    estimates = []
    for _ in range(iterations):
        sample = rng.integers(0, len(labels), len(labels))
        sampled_labels = labels[sample]
        if np.unique(sampled_labels).size < 2:
            continue
        estimates.append(roc_auc_score(sampled_labels, scores[sample]))
    if not estimates:
        return (float("nan"), float("nan"))
    return tuple(np.quantile(estimates, [0.025, 0.975]))


def metrics_at_threshold(labels: pd.Series, scores: pd.Series, threshold: float) -> dict[str, float]:
    from sklearn.metrics import confusion_matrix

    predicted = (scores >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(labels, predicted, labels=[0, 1]).ravel()
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / (tn + fp + fn + tp)
    return {"tn": tn, "fp": fp, "fn": fn, "tp": tp, "precision": precision, "recall": recall, "f1": f1, "accuracy": accuracy}


def print_component_analysis(df: pd.DataFrame) -> None:
    from sklearn.metrics import roc_auc_score

    available = [column for column in OPTIONAL_COMPONENTS if column in df.columns]
    if not available:
        print("\nNo optional component columns found; skipping component analysis.")
        return

    print("\nCOMPONENT DIAGNOSTICS (not independent validation evidence)")
    print(f"{'Component':<24} {'AUC':<10} {'Mean@Conflict':<16} {'Mean@NoConflict':<16}")
    print("-" * 70)
    for column in available:
        values = pd.to_numeric(df[column], errors="coerce")
        valid = values.notna() & values.between(0, 1)
        usable = df.loc[valid]
        if len(usable) and usable["conflict_occurred"].nunique() == 2:
            auc_text = f"{roc_auc_score(usable['conflict_occurred'], values[valid]):.3f}"
        else:
            auc_text = "N/A"
        conflict_mean = values[df["conflict_occurred"] == 1].mean()
        no_conflict_mean = values[df["conflict_occurred"] == 0].mean()
        print(f"{OPTIONAL_COMPONENTS[column]:<24} {auc_text:<10} {conflict_mean:<16.3f} {no_conflict_mean:<16.3f}")


def make_plot(df: pd.DataFrame, auc: float, threshold: float, output: Path) -> None:
    os.environ.setdefault("MPLCONFIGDIR", str(output.parent / ".matplotlib"))
    import matplotlib.pyplot as plt
    from sklearn.metrics import confusion_matrix, precision_recall_curve, roc_curve

    labels = df["conflict_occurred"]
    scores = df["ewi"]
    fpr, tpr, _ = roc_curve(labels, scores)
    precision, recall, _ = precision_recall_curve(labels, scores)
    cm = confusion_matrix(labels, (scores >= threshold).astype(int), labels=[0, 1])

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    axes[0, 0].plot(fpr, tpr, linewidth=2, label=f"EWI (AUC={auc:.3f})")
    axes[0, 0].plot([0, 1], [0, 1], "k--", label="Random")
    axes[0, 0].set(xlabel="False Positive Rate", ylabel="True Positive Rate", title="ROC Curve")
    axes[0, 0].legend()
    axes[0, 0].grid(alpha=0.3)

    axes[0, 1].plot(recall, precision, linewidth=2)
    axes[0, 1].set(xlabel="Recall", ylabel="Precision", title="Precision-Recall Curve")
    axes[0, 1].grid(alpha=0.3)

    axes[1, 0].hist(scores[labels == 1], bins=20, alpha=0.7, label="Conflict", color="red", density=True)
    axes[1, 0].hist(scores[labels == 0], bins=20, alpha=0.7, label="No conflict", color="blue", density=True)
    axes[1, 0].axvline(threshold, color="black", linestyle="--", label=f"Threshold={threshold:.3f}")
    axes[1, 0].set(xlabel="Early Warning Index", ylabel="Density", title="EWI by Outcome")
    axes[1, 0].legend()

    axes[1, 1].imshow(cm, cmap="Blues")
    axes[1, 1].set(title=f"Confusion Matrix (threshold={threshold:.3f})", xlabel="Predicted (0, 1)", ylabel="Actual (0, 1)", xticks=[0, 1], yticks=[0, 1])
    for (row, col), value in np.ndenumerate(cm):
        axes[1, 1].text(col, row, str(value), ha="center", va="center")

    fig.suptitle("Research diagnostic — not an operational validation")
    fig.tight_layout()
    fig.savefig(output, dpi=200, bbox_inches="tight")
    plt.close(fig)


def run(args: argparse.Namespace) -> int:
    print("=" * 70)
    print("SOUTH SUDAN EARLY WARNING SYSTEM - VALIDATION DIAGNOSTICS")
    print("=" * 70)

    try:
        df = load_dataset(args.input, args.allow_incomplete)
    except ValidationError as error:
        print(f"\nVALIDATION BLOCKED: {error}", file=sys.stderr)
        print("No performance claim or deployment recommendation was generated.", file=sys.stderr)
        return 2

    labels = df["conflict_occurred"].to_numpy()
    scores = df["ewi"].to_numpy()
    from sklearn.metrics import roc_auc_score, roc_curve

    auc = roc_auc_score(labels, scores)
    ci_low, ci_high = bootstrap_auc(labels, scores)
    fpr, tpr, thresholds = roc_curve(labels, scores)
    optimal_threshold = float(thresholds[int(np.argmax(tpr - fpr))])
    optimal_metrics = metrics_at_threshold(df["conflict_occurred"], df["ewi"], optimal_threshold)

    print(f"\nUsable rows: {len(df)}")
    print(f"  Conflicts: {int(labels.sum())}")
    print(f"  Non-conflicts: {int((labels == 0).sum())}")
    print(f"  ROC-AUC: {auc:.3f} (bootstrap 95% interval: {ci_low:.3f}–{ci_high:.3f})")
    print(f"  Diagnostic threshold (Youden index): {optimal_threshold:.3f}")
    print(f"  At threshold: precision={optimal_metrics['precision']:.3f}, recall={optimal_metrics['recall']:.3f}, F1={optimal_metrics['f1']:.3f}, accuracy={optimal_metrics['accuracy']:.3f}")
    print(f"  Confusion matrix: TN={optimal_metrics['tn']}, FP={optimal_metrics['fp']}, FN={optimal_metrics['fn']}, TP={optimal_metrics['tp']}")

    for threshold in [0.4, 0.5, 0.6, 0.7]:
        result = metrics_at_threshold(df["conflict_occurred"], df["ewi"], threshold)
        print(f"  threshold={threshold:.1f}: precision={result['precision']:.3f}, recall={result['recall']:.3f}, F1={result['f1']:.3f}")

    print_component_analysis(df)

    if "priority_class" in df.columns:
        print("\nPRIORITY CLASS DIAGNOSTICS")
        for priority in sorted(df["priority_class"].dropna().unique()):
            subset = df[df["priority_class"] == priority]
            if len(subset):
                print(f"  {PRIORITY_LABELS.get(int(priority), 'UNKNOWN')}: n={len(subset)}, observed conflict rate={subset['conflict_occurred'].mean():.3f}")

    if args.time_column:
        if args.time_column not in df.columns:
            print(f"WARNING: time column not found: {args.time_column}")
        else:
            dates = pd.to_datetime(df[args.time_column], errors="coerce", utc=True)
            print(f"\nTime coverage: {dates.min()} to {dates.max()}")
            print("WARNING: This script does not create a temporal holdout; see docs/validation.md.")
    else:
        print("\nWARNING: No time column supplied; this is not a historical backtest.")

    if not args.no_plot:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        output = args.output_dir / "validation_results.png"
        make_plot(df, auc, optimal_threshold, output)
        print(f"\nSaved diagnostic plot: {output}")

    print("\nNo deployment recommendation was generated. Metrics require an independent, time-split dataset.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run(parse_args()))
