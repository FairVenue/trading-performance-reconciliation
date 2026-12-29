"""Regression tests for the offline checker and its JSON interface."""

import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from scripts.check_hourly_returns import FIXTURE, compound


SCRIPT = FIXTURE.parents[1] / "scripts" / "check_hourly_returns.py"
CASES = {
    "partial_recovery": (-1000, 1110, "999.90", False),
    "full_recovery": (-1000, 1120, "1000.80", True),
    "small_gain": (-99, 100, "1000.001", True),
    "small_loss": (-1, 1, "999.99999", False),
    "flat": (0, 0, "1000", False),
}


class HourlyReturnTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(FIXTURE.read_text())
        self.results = {
            name: {"ending_equity": end, "positive": positive}
            for name, (_, _, end, positive) in CASES.items()
        }

    def run_checker(self, raw=None):
        with tempfile.TemporaryDirectory() as workdir:
            args = [sys.executable, str(SCRIPT)]
            if raw is not None:
                Path(workdir, "results.json").write_text(raw)
                args.append("results.json")
            return subprocess.run(args, cwd=workdir, capture_output=True, text=True)

    def test_inputs_and_reference(self):
        self.assertEqual(self.data["starting_equity"], "1000")
        self.assertEqual(self.data["external_flows"], [])
        self.assertEqual(self.data["cases"].keys(), CASES.keys())
        for name, (first, second, _, _) in CASES.items():
            hours = self.data["cases"][name]["hourly_net_bps"]
            self.assertEqual(hours, [first, second] + [0] * 22)
        result = self.run_checker()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), self.results)

    def test_user_results(self):
        self.results["small_gain"]["ending_equity"] = "1000.00100"
        result = self.run_checker(json.dumps(self.results))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rounded_value_and_wrong_sign(self):
        self.results["small_gain"] = {"ending_equity": "1000.00", "positive": False}
        result = self.run_checker(json.dumps(self.results))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("small_gain.ending_equity", result.stderr)
        self.assertIn("small_gain.positive", result.stderr)

    def test_invalid_results(self):
        for raw in [
            "{}",
            '{"flat": {}, "flat": {}}',
            json.dumps(dict(self.results, extra={})),
            json.dumps(self.results).replace('"999.90"', '999.90'),
            json.dumps(self.results).replace('"1000"', '"NaN"'),
            json.dumps(self.results).replace('false', '0'),
        ]:
            with self.subTest(raw=raw):
                self.assertNotEqual(self.run_checker(raw).returncode, 0)

    def test_all_hours_preserve_precision(self):
        result = compound(Decimal("1000"), [1] * 24)
        expected = 1000 * Fraction(10001, 10000) ** 24
        self.assertEqual(Fraction(result["ending_equity"]), expected)

    def test_bad_hours(self):
        for hours in [[0] * 23, [0] * 25, [False] * 24, [0.1] * 24]:
            with self.assertRaises(ValueError):
                compound(Decimal("1000"), hours)


if __name__ == "__main__":
    unittest.main()
