"""Run exact calculations and Monte Carlo simulations for the blind-box project."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import pandas as pd

from blindbox_models import (
    RULES,
    RULE_LABELS,
    exact_distribution,
    exact_summary,
    simulate,
    simulation_summary,
)


def parse_args():
    parser = argparse.ArgumentParser(description="盲盒集齊機率：Python 精確解與模擬")
    parser.add_argument("--ks", nargs="+", type=int, default=[3, 4, 6, 8, 10, 12],
                        help="要分析的款式數，例如 --ks 3 4 6 8 10 12")
    parser.add_argument("--simulations", type=int, default=100_000,
                        help="每個 k × 機制的模擬次數，預設 100000")
    parser.add_argument("--seed", type=int, default=20261221,
                        help="亂數種子，預設 20261221")
    parser.add_argument("--tail-tol", type=float, default=1e-12,
                        help="精確分布的尾端機率容許值，預設 1e-12")
    parser.add_argument("--output", type=str, default="output",
                        help="輸出資料夾，預設 output")
    parser.add_argument("--no-sim", action="store_true",
                        help="只計算精確解，不進行模擬")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.simulations < 1:
        raise SystemExit("錯誤：--simulations 必須至少為 1。")
    if any(k < 1 for k in args.ks):
        raise SystemExit("錯誤：所有 k 都必須是正整數。")

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    exact_summary_rows = []
    exact_distribution_rows = []
    simulation_summary_rows = []
    simulation_result_frames = []
    cross_rows = []

    rule_seed_index = {"random": 0, "exchange": 1, "box": 2}

    for k in args.ks:
        for rule in RULES:
            summary = exact_summary(k, rule, args.tail_tol)
            summary["rule_label"] = RULE_LABELS[rule]
            exact_summary_rows.append(summary)

            pmf, _moments = exact_distribution(k, rule, args.tail_tol)
            cdf = pmf.cumsum()
            for draws, probability in enumerate(pmf):
                if probability > 0 or cdf[draws] > 0:
                    exact_distribution_rows.append({
                        "k": k,
                        "rule": rule,
                        "rule_label": RULE_LABELS[rule],
                        "draws": draws,
                        "pmf": float(probability),
                        "cdf": float(cdf[draws]),
                        "survival": max(0.0, 1.0 - float(cdf[draws])),
                    })

            if not args.no_sim:
                # Different, deterministic streams for each k/rule combination.
                combo_seed = args.seed + 10_007 * k + 1_000_003 * rule_seed_index[rule]
                values = simulate(k, rule, args.simulations, combo_seed)
                sim_stats = simulation_summary(values)
                sim_row = {
                    "k": k,
                    "rule": rule,
                    "rule_label": RULE_LABELS[rule],
                    "seed": combo_seed,
                    **sim_stats,
                }
                simulation_summary_rows.append(sim_row)
                simulation_result_frames.append(pd.DataFrame({
                    "simulation_id": range(1, args.simulations + 1),
                    "k": k,
                    "rule": rule,
                    "rule_label": RULE_LABELS[rule],
                    "draws": values,
                }))

                exact_mean = summary["mean"]
                se = sim_stats["mean_se"]
                cross_rows.append({
                    "k": k,
                    "rule": rule,
                    "exact_mean_python": exact_mean,
                    "simulation_mean_python": sim_stats["mean"],
                    "mean_difference": sim_stats["mean"] - exact_mean,
                    "mean_se": se,
                    "mean_difference_in_SE": ((sim_stats["mean"] - exact_mean) / se) if se > 0 else 0.0,
                    "exact_q95_python": summary["q95"],
                    "simulation_q95_python": sim_stats["q95"],
                    "exact_q99_python": summary["q99"],
                    "simulation_q99_python": sim_stats["q99"],
                })

    pd.DataFrame(exact_summary_rows).to_csv(output_dir / "python_exact_summary.csv", index=False)
    pd.DataFrame(exact_distribution_rows).to_csv(output_dir / "python_exact_distribution.csv", index=False)

    if not args.no_sim:
        pd.DataFrame(simulation_summary_rows).to_csv(output_dir / "python_simulation_summary.csv", index=False)
        pd.concat(simulation_result_frames, ignore_index=True).to_csv(
            output_dir / "python_simulation_results.csv", index=False
        )
        pd.DataFrame(cross_rows).to_csv(output_dir / "python_simulation_check.csv", index=False)

    print("\nPython 精確解已完成：")
    print(pd.DataFrame(exact_summary_rows)[["k", "rule", "mean", "sd", "q95", "q99"]].to_string(index=False))
    if not args.no_sim:
        print("\nPython 模擬摘要：")
        print(pd.DataFrame(simulation_summary_rows)[["k", "rule", "mean", "sd", "q95", "q99"]].to_string(index=False))
    print(f"\n輸出位置：{output_dir.resolve()}")
    print("下一步請執行 R/run_analysis.R，獨立重算精確解並與 Python 結果比較。")


if __name__ == "__main__":
    main()
