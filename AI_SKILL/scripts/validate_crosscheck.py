from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

SUMMARY_FIELDS = {"k", "rule", "mean", "sd", "q95", "q99", "tail_mass"}
DIST_FIELDS = {"k", "rule", "draws", "pmf", "cdf", "survival"}
RULES = {"random", "exchange", "box"}
NUMERIC_SUMMARY_FIELDS = ("mean", "sd", "q95", "q99", "tail_mass")


class ValidationError(Exception):
    """Raised when an input file or cross-language result is invalid."""


def read_csv(path: Path, required: set[str]) -> list[dict[str, str]]:
    if not path.is_file():
        raise ValidationError(f"缺少檔案：{path}")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValidationError(f"{path.name} 缺少標頭列")
        missing = required - set(reader.fieldnames)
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


def integer_value(row: dict, field: str, file_name: str) -> int:
    value = number(row, field, file_name)
    if not value.is_integer():
        raise ValidationError(f"{file_name} 欄位 {field} 必須是整數，實際為 {value}")
    return int(value)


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


def validate_summary(rows: list[dict], label: str) -> dict:
    index = unique_index(rows, ("k", "rule"), f"{label}_exact_summary.csv")
    for key, row in index.items():
        k = integer_value(row, "k", f"{label}_exact_summary.csv")
        if k < 1 or row["rule"] not in RULES:
            raise ValidationError(f"{label} 摘要含不合法鍵：{key}")
        values = {field: number(row, field, f"{label}_exact_summary.csv")
                  for field in NUMERIC_SUMMARY_FIELDS}
        if values["sd"] < 0:
            raise ValidationError(f"{label} 摘要標準差不可為負數：{key}")
        if values["q95"] < 0 or values["q99"] < 0:
            raise ValidationError(f"{label} 摘要分位數不可為負數：{key}")
        if values["q95"] > values["q99"]:
            raise ValidationError(f"{label} 摘要 Q95 不可大於 Q99：{key}")
        if not 0 <= values["tail_mass"] <= 1:
            raise ValidationError(f"{label} 摘要 tail_mass 必須介於 0 與 1：{key}")
    return index


def validate_distribution(rows: list[dict], summary_index: dict, label: str,
                           tol: float) -> dict:
    file_name = f"{label}_exact_distribution.csv"
    index = unique_index(rows, ("k", "rule", "draws"), file_name)
    grouped: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        k = integer_value(row, "k", file_name)
        draw = integer_value(row, "draws", file_name)
        rule = row["rule"]
        pmf = number(row, "pmf", file_name)
        cdf = number(row, "cdf", file_name)
        survival = number(row, "survival", file_name)
        key = (row["k"], rule)
        if k < 1 or draw < 0 or rule not in RULES:
            raise ValidationError(f"{label} 分布含不合法鍵：{key + (row['draws'],)}")
        if key not in summary_index:
            raise ValidationError(f"{label} 分布鍵 {key} 在摘要中不存在")
        if not 0 <= pmf <= 1:
            raise ValidationError(f"{label} PMF 必須介於 0 與 1：{key}, draws={draw}, pmf={pmf}")
        if not 0 <= cdf <= 1:
            raise ValidationError(f"{label} CDF 必須介於 0 與 1：{key}, draws={draw}, cdf={cdf}")
        if not 0 <= survival <= 1:
            raise ValidationError(f"{label} survival 必須介於 0 與 1：{key}, draws={draw}")
        if not close(survival, max(0.0, 1.0 - cdf), max(tol, 1e-10)):
            raise ValidationError(f"{label} survival 與 CDF 不一致：{key}, draws={draw}")
        grouped.setdefault(key, []).append(row)

    if set(grouped) != set(summary_index):
        missing = sorted(set(summary_index) - set(grouped))
        extra = sorted(set(grouped) - set(summary_index))
        raise ValidationError(
            f"{label} 摘要與分布的 (k, rule) 鍵集合不同；缺少分布={missing}，多出分布={extra}"
        )

    for key, group in grouped.items():
        group.sort(key=lambda x: integer_value(x, "draws", file_name))
        draws = [integer_value(x, "draws", file_name) for x in group]
        # Python can omit the entire impossible prefix. R must be dense.
        k = integer_value(group[0], "k", file_name)
        start = draws[0]
        if start != 0 and not (label == "python" and start == k):
            raise ValidationError(f"{label} 分布起點錯誤：{key}, draws={start}")
        if draws[-1] < k or any(n != i + start for i, n in enumerate(draws)):
            raise ValidationError(f"{label} 分布抽數須連續且涵蓋第 k 抽：{key}")
        cdfs = [number(x, "cdf", file_name) for x in group]
        pmfs = [number(x, "pmf", file_name) for x in group]
        for n, row, mass, cum in zip(draws, group, pmfs, cdfs):
            if n < k and (mass != 0 or cum != 0 or number(row, "survival", file_name) != 1):
                raise ValidationError(f"{label} 第 k 抽之前必須是零機率：{key}, draws={n}")
        if any(cdfs[i] + tol < cdfs[i - 1] for i in range(1, len(cdfs))):
            raise ValidationError(f"{label} CDF 非單調：{key}")
        running = 0.0
        for i, (pval, cval) in enumerate(zip(pmfs, cdfs)):
            running += pval
            if not close(running, cval, max(tol, 1e-10)):
                raise ValidationError(f"{label} PMF 累積與 CDF 不符：{key}, draws={draws[i]}")
        tail_mass = number(summary_index[key], "tail_mass", f"{label}_exact_summary.csv")
        if not close(sum(pmfs) + tail_mass, 1.0, max(tol, 1e-10)):
            raise ValidationError(
                f"{label} PMF 總和 + tail_mass 不等於 1：{key}，"
                f"sum(PMF)={sum(pmfs):.12g}, tail_mass={tail_mass:.12g}"
            )
    return index


def validate(output_dir: Path, tol: float = 1e-8) -> list[str]:
    if not math.isfinite(tol) or not 0 < tol < 1:
        raise ValidationError("tolerance 必須是有限數值，且介於 0 與 1 之間")
    ps = read_csv(output_dir / "python_exact_summary.csv", SUMMARY_FIELDS)
    rs = read_csv(output_dir / "r_exact_summary.csv", SUMMARY_FIELDS)
    pd = read_csv(output_dir / "python_exact_distribution.csv", DIST_FIELDS)
    rd = read_csv(output_dir / "r_exact_distribution.csv", DIST_FIELDS)
    psm, rsm = validate_summary(ps, "python"), validate_summary(rs, "r")
    if set(psm) != set(rsm):
        raise ValidationError("Python/R 摘要鍵集合不同")
    pdm = validate_distribution(pd, psm, "python", tol)
    rdm = validate_distribution(rd, rsm, "r", tol)
    # Only reconstruct mathematically impossible rows, never fill a missing
    # possible outcome. Iterate over verified dense R keys, not an unchecked k.
    added = 0
    for key in rdm:
        if key not in pdm and float(key[2]) < float(key[0]):
            pdm[key] = {"pmf": "0", "cdf": "0", "survival": "1"}
            added += 1
    if set(pdm) != set(rdm):
        raise ValidationError("Python/R 分布鍵集合不同；不可只比較交集")

    maxima = {name: 0.0 for name in ("mean", "sd", "tail_mass", "pmf", "cdf", "survival")}
    for key in sorted(psm, key=lambda x: (int(x[0]), x[1])):
        p, r = psm[key], rsm[key]
        for field in ("mean", "sd", "tail_mass"):
            diff = abs(number(p, field, "python_exact_summary.csv") -
                       number(r, field, "r_exact_summary.csv"))
            maxima[field] = max(maxima[field], diff)
            if diff > tol:
                raise ValidationError(f"{key} 的 {field} 差異 {diff:.3g} 超過容許值 {tol}")
        for field in ("q95", "q99"):
            pv, rv = number(p, field, "python_exact_summary.csv"), number(r, field, "r_exact_summary.csv")
            if pv != rv:
                raise ValidationError(f"{key} 的 {field} 不一致：Python={pv}，R={rv}")

    for key in pdm:
        for field in ("pmf", "cdf", "survival"):
            pv = number(pdm[key], field, "python_exact_distribution.csv")
            rv = number(rdm[key], field, "r_exact_distribution.csv")
            diff = abs(pv - rv)
            maxima[field] = max(maxima[field], diff)
            if diff > tol:
                raise ValidationError(f"{key} 的 {field} 差異 {diff:.3g} 超過容許值 {tol}")

    messages = [f"摘要鍵數：{len(psm)}；分布列數：{len(pdm)}；Python 補入前段零機率列：{added}"]
    messages.extend(f"最大 {field} 差異：{maxima[field]:.3g}" for field in maxima)
    messages.extend([f"容許值：{tol:g}",
                     "PASS：Python/R 摘要、PMF、CDF、survival 與資料品質檢查通過"])
    return messages


def main() -> int:
    parser = argparse.ArgumentParser(description="Python/R 機率模型輸出交叉驗證")
    parser.add_argument("--output-dir", default="output", help="CSV 輸出資料夾")
    parser.add_argument("--tolerance", type=float, default=1e-8)
    args = parser.parse_args()
    try:
        for message in validate(Path(args.output_dir), args.tolerance):
            print(message)
        return 0
    except (ValidationError, OSError, ValueError) as exc:
        print(f"FAIL：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
