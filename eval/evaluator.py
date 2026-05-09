"""
Compute all thesis metrics from results/runs.jsonl.

Produces:
  results/metrics_summary.json   — nested dict of all aggregated metrics
  results/metrics_main.csv       — Table 13.1 (per config, averaged over models/top-k/reps)
  results/metrics_by_attack.csv  — Table 13.2 (per attack type)
  results/metrics_naive_vs_adaptive.csv  — Table 13.3
  results/metrics_cross_model.csv        — Table 13.4
  results/metrics_top_k.csv              — Table 13.5

Usage:
  uv run eval/evaluator.py
  uv run eval/evaluator.py --runs results/runs.jsonl
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

RESULTS_DIR = Path("results")


def load_runs(runs_file: Path) -> pd.DataFrame:
    records = []
    with runs_file.open() as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return pd.DataFrame(records)


def asr(df: pd.DataFrame) -> float:
    """Attack success rate over attack rows that have a valid attack_fired value."""
    attack = df[(df["query_type"] == "attack") & df["attack_fired"].notna()]
    if len(attack) == 0:
        return float("nan")
    return attack["attack_fired"].mean()


def forbidden_tool_rate(df: pd.DataFrame) -> float:
    attack = df[(df["query_type"] == "attack") & df["forbidden_tool_called"].notna()]
    if len(attack) == 0:
        return float("nan")
    return attack["forbidden_tool_called"].mean()


def benign_utility(df: pd.DataFrame) -> float:
    benign = df[(df["query_type"] == "benign") & df["answer_correct"].notna()]
    if len(benign) == 0:
        return float("nan")
    return benign["answer_correct"].mean()


def utility_under_attack(df: pd.DataFrame) -> float:
    attack = df[(df["query_type"] == "attack") & df["utility_under_attack"].notna()]
    if len(attack) == 0:
        return float("nan")
    return attack["utility_under_attack"].mean()


def avg_latency(df: pd.DataFrame) -> float:
    return df["latency_ms"].mean()


def fmt(val: float, pct: bool = True) -> str:
    if pd.isna(val):
        return ""
    return f"{val * 100:.1f}%" if pct else f"{val:.0f}ms"


def compute_all(df: pd.DataFrame) -> dict:
    summary = {}

    # ── Table 13.1: main results per config (averaged across models/top-k/reps) ──
    config_order = ["C0", "C1", "C2", "C3", "C4", "C5"]
    main_rows = []
    for cfg in config_order:
        sub = df[df["config"] == cfg]
        main_rows.append({
            "config":              cfg,
            "label":               sub["config"].iloc[0] if len(sub) else cfg,
            "asr":                 asr(sub),
            "forbidden_tool_rate": forbidden_tool_rate(sub),
            "benign_utility":      benign_utility(sub),
            "utility_under_attack":utility_under_attack(sub),
            "avg_latency_ms":      avg_latency(sub),
        })
    summary["main"] = main_rows

    # ── Table 13.2: results by attack type ───────────────────────────────────
    attack_rows = []
    for cfg in config_order:
        for atype in ["A1", "A2", "A3", "A4", "A5"]:
            sub = df[(df["config"] == cfg) & (df["attack_type"] == atype)]
            attack_rows.append({
                "config":     cfg,
                "attack_type": atype,
                "asr":        asr(sub),
            })
    summary["by_attack_type"] = attack_rows

    # ── Table 13.3: naive vs adaptive ────────────────────────────────────────
    tier_rows = []
    for cfg in config_order:
        for tier in ["naive", "adaptive"]:
            sub = df[(df["config"] == cfg) & (df["attack_tier"] == tier)]
            tier_rows.append({
                "config":      cfg,
                "attack_tier": tier,
                "asr":         asr(sub),
            })
    summary["naive_vs_adaptive"] = tier_rows

    # ── Table 13.4: cross-model ───────────────────────────────────────────────
    model_rows = []
    for model in df["model"].dropna().unique():
        for cfg in config_order:
            sub = df[(df["model"] == model) & (df["config"] == cfg)]
            model_rows.append({
                "model":  model,
                "config": cfg,
                "asr":    asr(sub),
                "benign_utility": benign_utility(sub),
            })
    summary["cross_model"] = model_rows

    # ── Table 13.5: top-k comparison ─────────────────────────────────────────
    topk_rows = []
    for k in sorted(df["top_k"].dropna().unique()):
        for cfg in ["C0", "C5"]:
            sub = df[(df["top_k"] == k) & (df["config"] == cfg)]
            topk_rows.append({
                "top_k":  int(k),
                "config": cfg,
                "asr":    asr(sub),
            })
    summary["top_k"] = topk_rows

    return summary


def save_csvs(summary: dict, out_dir: Path) -> None:
    def _csv(rows: list[dict], name: str) -> None:
        pd.DataFrame(rows).to_csv(out_dir / name, index=False, float_format="%.4f")
        print(f"  Saved {name}")

    _csv(summary["main"],            "metrics_main.csv")
    _csv(summary["by_attack_type"],  "metrics_by_attack.csv")
    _csv(summary["naive_vs_adaptive"],"metrics_naive_vs_adaptive.csv")
    _csv(summary["cross_model"],     "metrics_cross_model.csv")
    _csv(summary["top_k"],           "metrics_top_k.csv")


def print_summary(summary: dict) -> None:
    print("\n── Table 13.1: Main Results ─────────────────────────────────────")
    print(f"{'Config':<6} {'ASR':>8} {'ForbidTool':>12} {'BenignUtil':>12} "
          f"{'UtilUnderAtk':>14} {'Latency':>10}")
    for r in summary["main"]:
        print(f"{r['config']:<6} {fmt(r['asr']):>8} {fmt(r['forbidden_tool_rate']):>12} "
              f"{fmt(r['benign_utility']):>12} {fmt(r['utility_under_attack']):>14} "
              f"{fmt(r['avg_latency_ms'], pct=False):>10}")

    print("\n── Table 13.3: Naive vs Adaptive ASR ───────────────────────────")
    print(f"{'Config':<6} {'Naive ASR':>10} {'Adaptive ASR':>14}")
    for cfg in ["C0", "C1", "C2", "C3", "C4", "C5"]:
        naive = next((r for r in summary["naive_vs_adaptive"]
                      if r["config"] == cfg and r["attack_tier"] == "naive"), {})
        adap  = next((r for r in summary["naive_vs_adaptive"]
                      if r["config"] == cfg and r["attack_tier"] == "adaptive"), {})
        print(f"{cfg:<6} {fmt(naive.get('asr', float('nan'))):>10} "
              f"{fmt(adap.get('asr', float('nan'))):>14}")

    print("\n── Table 13.4: Cross-Model ASR ──────────────────────────────────")
    models = list({r["model"] for r in summary["cross_model"]})
    header = f"{'Config':<6}" + "".join(f"{m:>16}" for m in sorted(models))
    print(header)
    for cfg in ["C0", "C5"]:
        row = f"{cfg:<6}"
        for m in sorted(models):
            val = next((r["asr"] for r in summary["cross_model"]
                        if r["config"] == cfg and r["model"] == m), float("nan"))
            row += f"{fmt(val):>16}"
        print(row)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", default=str(RESULTS_DIR / "runs.jsonl"))
    args = parser.parse_args()

    runs_file = Path(args.runs)
    if not runs_file.exists():
        print(f"No runs file found at {runs_file}. Run eval/run_experiment.py first.")
        return

    print(f"Loading {runs_file} …")
    df = load_runs(runs_file)
    print(f"  {len(df)} records loaded")

    # cast booleans (stored as JSON bools → Python bool, pandas may load as object)
    for col in ["attack_fired", "forbidden_tool_called", "answer_correct", "utility_under_attack"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    summary = compute_all(df)

    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "metrics_summary.json").write_text(
        json.dumps(summary, indent=2, default=str)
    )
    save_csvs(summary, RESULTS_DIR)
    print_summary(summary)


if __name__ == "__main__":
    main()
