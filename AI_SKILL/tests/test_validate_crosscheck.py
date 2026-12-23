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
    rows, cdf = [], 0.0
    for n in range(finish + 1):
        pmf = 1.0 if n == finish else 0.0
        cdf += pmf
        rows.append({"k": str(k), "rule": rule, "draws": str(n),
                     "pmf": str(pmf), "cdf": str(cdf),
                     "survival": str(max(0.0, 1.0 - cdf))})
    return rows


def write_case(folder, k=6):
    summary, dist = [], []
    for rule in ("random", "exchange", "box"):
        finish = 1 if k == 1 else k
        summary.append({"k": str(k), "rule": rule, "mean": str(finish),
                        "sd": "0", "q95": str(finish), "q99": str(finish),
                        "tail_mass": "0"})
        dist.extend(fixture_rows(k, rule, finish))
    for lang in ("python", "r"):
        write_csv(folder / f"{lang}_exact_summary.csv", summary)
        write_csv(folder / f"{lang}_exact_distribution.csv", dist)


class CrosscheckSkillTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name)
        write_case(self.folder)

    def tearDown(self):
        self.tmp.cleanup()

    def mutate_csv(self, filename, mutate):
        path = self.folder / filename
        with path.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        mutate(rows)
        write_csv(path, rows)

    def test_compact_python_matches_dense_r(self):
        self.mutate_csv("python_exact_distribution.csv",
                        lambda rows: rows.__setitem__(slice(None), [x for x in rows if x["draws"] == "6"]))
        self.assertIn("零機率列：18", validate(self.folder)[0])

    def test_partial_prefix_rejected(self):
        self.mutate_csv("python_exact_distribution.csv", lambda rows: rows.pop(0))
        with self.assertRaisesRegex(ValidationError, "起點"):
            validate(self.folder)

    def test_gap_rejected(self):
        self.mutate_csv("python_exact_distribution.csv", lambda rows: rows.pop(3))
        with self.assertRaisesRegex(ValidationError, "連續"):
            validate(self.folder)

    def test_missing_first_possible_draw(self):
        self.mutate_csv("python_exact_distribution.csv", lambda rows: rows[6].update(draws="7"))
        with self.assertRaisesRegex(ValidationError, "連續"):
            validate(self.folder)

    def test_impossible_early_finish(self):
        self.mutate_csv("r_exact_distribution.csv", lambda rows: rows[0].update(pmf="1", cdf="1", survival="0"))
        with self.assertRaisesRegex(ValidationError, "零機率"):
            validate(self.folder)

    def test_dense_r_required(self):
        self.mutate_csv("r_exact_distribution.csv",
                        lambda rows: rows.__setitem__(slice(None), [x for x in rows if x["draws"] == "6"]))
        with self.assertRaisesRegex(ValidationError, "起點"):
            validate(self.folder)

    def test_normal_six_style_case(self):
        self.assertTrue(any("PASS" in x for x in validate(self.folder)))

    def test_boundary_one_style_case(self):
        write_case(self.folder, k=1)
        self.assertTrue(any("PASS" in x for x in validate(self.folder)))

    def test_duplicate_summary_key_is_rejected(self):
        self.mutate_csv("r_exact_summary.csv", lambda rows: rows.append(rows[0].copy()))
        with self.assertRaisesRegex(ValidationError, "重複鍵"):
            validate(self.folder)

    def test_negative_tail_mass_is_rejected(self):
        self.mutate_csv("python_exact_summary.csv", lambda rows: rows[0].update(tail_mass="-0.1"))
        with self.assertRaisesRegex(ValidationError, "tail_mass"):
            validate(self.folder)

    def test_tail_mass_above_one_is_rejected(self):
        self.mutate_csv("python_exact_summary.csv", lambda rows: rows[0].update(tail_mass="1.1"))
        with self.assertRaisesRegex(ValidationError, "tail_mass"):
            validate(self.folder)

    def test_negative_pmf_is_rejected(self):
        self.mutate_csv("python_exact_distribution.csv", lambda rows: rows[0].update(pmf="-0.01"))
        with self.assertRaisesRegex(ValidationError, "PMF"):
            validate(self.folder)

    def test_cdf_above_one_is_rejected(self):
        self.mutate_csv("r_exact_distribution.csv", lambda rows: rows[-1].update(cdf="1.01", survival="0"))
        with self.assertRaisesRegex(ValidationError, "CDF"):
            validate(self.folder)

    def test_fractional_draw_index_is_rejected(self):
        self.mutate_csv("python_exact_distribution.csv", lambda rows: rows[0].update(draws="0.5"))
        with self.assertRaisesRegex(ValidationError, "必須是整數"):
            validate(self.folder)

    def test_summary_distribution_key_mismatch_is_rejected(self):
        self.mutate_csv("python_exact_distribution.csv",
                        lambda rows: rows.__setitem__(slice(None),
                            [row for row in rows if row["rule"] != "box"]))
        with self.assertRaisesRegex(ValidationError, "摘要與分布"):
            validate(self.folder)

    def test_invalid_rule_is_rejected(self):
        self.mutate_csv("r_exact_summary.csv", lambda rows: rows[0].update(rule="unknown"))
        with self.assertRaisesRegex(ValidationError, "不合法鍵"):
            validate(self.folder)

    def test_q95_greater_than_q99_is_rejected(self):
        self.mutate_csv("python_exact_summary.csv", lambda rows: rows[0].update(q95="7", q99="6"))
        with self.assertRaisesRegex(ValidationError, "Q95"):
            validate(self.folder)

    def test_python_r_pmf_difference_is_rejected(self):
        # Keep the CDF internally valid while making one language's PMF disagree.
        self.mutate_csv("r_exact_distribution.csv", lambda rows: rows[0].update(pmf="0.01"))
        with self.assertRaises(ValidationError):
            validate(self.folder)

    def test_nonfinite_tolerance_is_rejected(self):
        with self.assertRaisesRegex(ValidationError, "tolerance"):
            validate(self.folder, float("nan"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
