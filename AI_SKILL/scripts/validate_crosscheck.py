from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

SUMMARY_FIELDS = {"k", "rule", "mean", "sd", "q95", "q99", "tail_mass"}
DIST_FIELDS = {"k", "rule", "draws", "pmf", "cdf", "survival"}
RULES = {"random", "exchange", "box"}


class ValidationError(Exception):
    pass


def read_csv(path: Path, required: set[str]) -> list[dict]:
    if not path.exists():
        raise ValidationError(f"缺少檔案：{path}")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = set(reader.fieldnames or [])
        missing = required - fields
        if missing:
            raise ValidationError(f"{path.name} 缺少欄位：{sorted(missing)}")
        rows = list(reader)
    if not rows:
        raise ValidationError(f"{path.name} 沒有資料列")
    return rows


def number(row: dict, field: str, file_name: str) -> float:
    try:
        value = float(row[field])
    except (TypeError, ValueError, KeyError):
        raise ValidationError(f"{file_name} 欄位 {field} 不是數值")
    if not math.isfinite(value):
        raise ValidationError(f"{file_name} 欄位 {field} 含 NaN/Inf")
    return value


def unique_index(rows: list[dict], keys: tuple[str, ...], file_name: str) -> dict:
    out = {}
    for row in rows:
        key = tuple(row[k] for k in keys)
        if key in out:
            raise ValidationError(f"{file_name} 發現重複鍵：{key}")
        out[key] = row
    return out


def close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol


def validate(output_dir: Path, tol: float = 1e-8) -> list[str]:
    ps = read_csv(output_dir / "python_exact_summary.csv", SUMMARY_FIELDS)
    rs = read_csv(output_dir / "r_exact_summary.csv", SUMMARY_FIELDS)
    pd = read_csv(output_dir / "python_exact_distribution.csv", DIST_FIELDS)
    rd = read_csv(output_dir / "r_exact_distribution.csv", DIST_FIELDS)

    psm = unique_index(ps, ("k", "rule"), "python_exact_summary.csv")
    rsm = unique_index(rs, ("k", "rule"), "r_exact_summary.csv")
    pdm = unique_index(pd, ("k", "rule", "draws"), "python_exact_distribution.csv")
    rdm = unique_index(rd, ("k", "rule", "draws"), "r_exact_distribution.csv")

    if set(psm) != set(rsm):
        raise ValidationError("Python/R 摘要鍵集合不同")
    if set(pdm) != set(rdm):
        raise ValidationError("Python/R 分布鍵集合不同；不可只比較交集")

    messages = []
    max_mean = max_sd = max_cdf = 0.0
    for key in sorted(psm, key=lambda x: (int(x[0]), x[1])):
        p, r = psm[key], rsm[key]
        for field in ("mean", "sd"):
            diff = abs(number(p, field, "python_exact_summary.csv") -
                       number(r, field, "r_exact_summary.csv"))
            if field == "mean":
                max_mean = max(max_mean, diff)
            else:
                max_sd = max(max_sd, diff)
            if diff > tol:
                raise ValidationError(f"{key} 的 {field} 差異 {diff:.3g} 超過容許值 {tol}")
        for field in ("q95", "q99"):
            if number(p, field, "python_exact_summary.csv") != number(r, field, "r_exact_summary.csv"):
                raise ValidationError(f"{key} 的 {field} 不一致")
        tail_diff = abs(number(p, "tail_mass", "python_exact_summary.csv") -
                        number(r, "tail_mass", "r_exact_summary.csv"))
        if tail_diff > max(tol, 1e-10):
            raise ValidationError(f"{key} 的 tail_mass 差異 {tail_diff:.3g}")
        if int(key[0]) < 1 or key[1] not in RULES:
            raise ValidationError(f"不合法摘要鍵：{key}")

    # Validate each language's distribution and then compare exact CDF values.
    for label, rows, index in (
        ("Python", pd, pdm), ("R", rd, rdm)
    ):
        grouped: dict[tuple[str, str], list[dict]] = {}
        for row in rows:
            k = int(number(row, "k", f"{label} distribution"))
            draw = int(number(row, "draws", f"{label} distribution"))
            pmf = number(row, "pmf", f"{label} distribution")
            cdf = number(row, "cdf", f"{label} distribution")
            survival = number(row, "survival", f"{label} distribution")
            if k < 1 or draw < 0 or pmf < -tol:
                raise ValidationError(f"{label} 分布有非法 k/draws/pmf：{k, draw, pmf}")
            if not close(survival, max(0.0, 1.0-cdf), max(tol, 1e-10)):
                raise ValidationError(f"{label} survival 與 CDF 不一致：{k, row['rule'], draw}")
            grouped.setdefault((row["k"], row["rule"]), []).append(row)

        for key, group in grouped.items():
            group.sort(key=lambda x: int(x["draws"]))
            draws = [int(x["draws"]) for x in group]
            if draws != list(range(len(draws))):
                raise ValidationError(f"{label} 分布抽數索引不連續：{key}")
            cdfs = [number(x, "cdf", label) for x in group]
            pmfs = [number(x, "pmf", label) for x in group]
            summary_key = (key[0], key[1])
            summary_row = (psm if label == "Python" else rsm)[summary_key]
            tail_mass = number(summary_row, "tail_mass", f"{label} summary")
            if abs(sum(pmfs) + tail_mass - 1.0) > max(tol, 1e-10):
                raise ValidationError(f"{label} PMF 總和 + tail_mass 不等於 1：{key}")
            if any(cdfs[i] + tol < cdfs[i-1] for i in range(1, len(cdfs))):
                raise ValidationError(f"{label} CDF 非單調：{key}")
            running = 0.0
            for i, (pval, cval) in enumerate(zip(pmfs, cdfs)):
                running += pval
                if not close(running, cval, max(tol, 1e-10)):
                    raise ValidationError(f"{label} PMF 累積與 CDF 不符：{key}, draws={i}")

    for key in pdm:
        pc = number(pdm[key], "cdf", "python_exact_distribution.csv")
        rc = number(rdm[key], "cdf", "r_exact_distribution.csv")
        diff = abs(pc-rc)
        max_cdf = max(max_cdf, diff)
        if diff > tol:
            raise ValidationError(f"{key} 的 CDF 差異 {diff:.3g} 超過容許值 {tol}")

    messages.append(f"摘要鍵數：{len(psm)}；分布列數：{len(pdm)}")
    messages.append(f"最大 mean 差異：{max_mean:.3g}")
    messages.append(f"最大 sd 差異：{max_sd:.3g}")
    messages.append(f"最大 CDF 差異：{max_cdf:.3g}")
    messages.append(f"容許值：{tol:g}")
    messages.append("PASS：Python/R 摘要、分布索引與數值檢查通過")
    return messages


def main() -> int:
    parser = argparse.ArgumentParser(description="Python/R 機率模型輸出交叉驗證")
    parser.add_argument("--output-dir", default="output", help="CSV 輸出資料夾")
    parser.add_argument("--tolerance", type=float, default=1e-8)
    args = parser.parse_args()
    if not (0 < args.tolerance < 1):
        print("FAIL：tolerance 必須介於 0 與 1 之間", file=sys.stderr)
        return 1
    try:
        for message in validate(Path(args.output_dir), args.tolerance):
            print(message)
        return 0
    except (ValidationError, OSError, ValueError) as exc:
        print(f"FAIL：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
