"""
PromptEdge — Evaluation Script

Runs the labeled dataset (tests/data/eval_prompts.json) through the
detection pipeline and computes:

  - Precision, Recall, False Positive Rate (FPR), F1
  - Per-category breakdown (secret / pii / injection / safe / borderline)
  - Average latency per prompt
  - Baseline (regex only) vs Layered (regex + Presidio) comparison

Outputs:
  - scripts/eval_results.json  (full results, for paper + record)
  - Console summary table

Usage (from backend/):
    python scripts/evaluate.py
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from pathlib import Path

# Ensure `app` is importable when run as a script
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.security.dlp_engine import inspect_pii  # noqa: E402
from app.security.prompt_inspection import inspect_prompt  # noqa: E402


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

DATASET_PATH = BACKEND_DIR / "tests" / "data" / "eval_prompts.json"
RESULTS_PATH = BACKEND_DIR / "scripts" / "eval_results.json"


# ---------------------------------------------------------------------------
# Detection runners
# ---------------------------------------------------------------------------

def run_baseline(text: str) -> list:
    """Baseline: regex-only inspection (secrets + injection)."""
    return inspect_prompt(text)


def run_layered(text: str) -> list:
    """Layered: regex (secrets + injection) + Presidio PII."""
    return inspect_prompt(text) + inspect_pii(text)


# ---------------------------------------------------------------------------
# Metric computation
# ---------------------------------------------------------------------------

def compute_metrics(y_true: list[bool], y_pred: list[bool]) -> dict:
    """
    y_true: expected_risky labels (ground truth)
    y_pred: predicted_risky flags (from detection)

    Returns TP, FP, TN, FN, precision, recall, fpr, f1.
    """
    tp = sum(1 for t, p in zip(y_true, y_pred) if t and p)
    fp = sum(1 for t, p in zip(y_true, y_pred) if not t and p)
    tn = sum(1 for t, p in zip(y_true, y_pred) if not t and not p)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t and not p)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall)
        else 0.0
    )

    return {
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "fpr": round(fpr, 4),
        "f1": round(f1, 4),
    }


# ---------------------------------------------------------------------------
# Evaluation driver
# ---------------------------------------------------------------------------

def evaluate(runner, prompts: list[dict]) -> dict:
    """Run `runner` on every prompt; return metrics + latency + per-category."""
    y_true = []
    y_pred = []
    latencies = []
    per_category = {}

    for p in prompts:
        text = p["text"]
        cat = p["category"]

        start = time.perf_counter()
        findings = runner(text)
        elapsed = (time.perf_counter() - start) * 1000  # ms

        predicted_risky = len(findings) > 0

        y_true.append(bool(p["expected_risky"]))
        y_pred.append(predicted_risky)
        latencies.append(elapsed)

        per_category.setdefault(cat, {"total": 0, "correct": 0, "false_pos": 0, "false_neg": 0})
        per_category[cat]["total"] += 1

        expected = bool(p["expected_risky"])
        if predicted_risky == expected:
            per_category[cat]["correct"] += 1
        elif predicted_risky and not expected:
            per_category[cat]["false_pos"] += 1
        elif not predicted_risky and expected:
            per_category[cat]["false_neg"] += 1

    overall = compute_metrics(y_true, y_pred)

    lat_stats = {
        "mean_ms": round(statistics.mean(latencies), 3),
        "median_ms": round(statistics.median(latencies), 3),
        "p95_ms": round(sorted(latencies)[int(len(latencies) * 0.95)], 3),
        "max_ms": round(max(latencies), 3),
    }

    return {
        "overall": overall,
        "latency": lat_stats,
        "per_category": per_category,
    }


def main() -> None:
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    prompts = data["prompts"]
    print(f"Loaded {len(prompts)} prompts from {DATASET_PATH.name}")

    print("\nRunning BASELINE (regex only)...")
    baseline = evaluate(run_baseline, prompts)

    print("Running LAYERED (regex + Presidio PII)...")
    layered = evaluate(run_layered, prompts)

    results = {
        "dataset_size": len(prompts),
        "baseline": baseline,
        "layered": layered,
    }

    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    # Console summary
    print("\n" + "=" * 64)
    print(f"{'Metric':<20} {'Baseline':>15} {'Layered':>15}")
    print("-" * 64)
    for key in ["precision", "recall", "fpr", "f1"]:
        print(f"{key:<20} {baseline['overall'][key]:>15} {layered['overall'][key]:>15}")
    print("-" * 64)
    print(f"{'mean latency (ms)':<20} {baseline['latency']['mean_ms']:>15} {layered['latency']['mean_ms']:>15}")
    print("=" * 64)

    print("\nPer-category (layered):")
    for cat, stats in layered["per_category"].items():
        print(f"  {cat:<12} correct={stats['correct']}/{stats['total']} "
              f"FP={stats['false_pos']} FN={stats['false_neg']}")

    print(f"\nFull results saved to: {RESULTS_PATH}")


if __name__ == "__main__":
    main()