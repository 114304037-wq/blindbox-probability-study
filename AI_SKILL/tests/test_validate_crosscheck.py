import csv
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_crosscheck import validate, ValidationError


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def fixture_rows(k, rule, finish):
    pmf = []
    for n in range(finish + 1):
        pmf.append(1.0 if n == finish else 0.0)
    rows = []
    cdf = 0.0
    for n, p in enumerate(pmf):
        cdf += p
        rows.append({
            "k": k, "rule": rule, "draws": n,
            "pmf": p, "cdf": cdf, "survival": max(0.0, 1.0-cdf)
        })
    return rows


def write_case(folder, k):
    summary, dist = [], []
    for rule in ("random", "exchange", "box"):
        # Synthetic point-mass fixtures test the validator mechanics only.
        finish = 1 if k == 1 else k
        summary.append({
            "k": k, "rule": rule, "mean": finish, "sd": 0,
            "q95": finish, "q99": finish, "tail_mass": 0
        })
        dist.extend(fixture_rows(k, rule, finish))
    for name in ("python", "r"):
        write_csv(folder / f"{name}_exact_summary.csv", summary)
        write_csv(folder / f"{name}_exact_distribution.csv", dist)


class CrosscheckSkillTests(unittest.TestCase):
    def test_normal_six_style_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            write_case(folder, 6)
            result = validate(folder)
            self.assertTrue(any("PASS" in x for x in result))

    def test_boundary_one_style_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            write_case(folder, 1)
            result = validate(folder)
            self.assertTrue(any("PASS" in x for x in result))

    def test_duplicate_summary_key_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            write_case(folder, 1)
            path = folder / "r_exact_summary.csv"
            with path.open("r", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            rows.append(rows[0])
            write_csv(path, rows)
            with self.assertRaises(ValidationError):
                validate(folder)


if __name__ == "__main__":
    unittest.main()
