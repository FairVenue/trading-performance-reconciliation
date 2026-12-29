"""Check exact daily returns across a transfer at the close of hour 12."""

import json
import unittest
from fractions import Fraction
from pathlib import Path

from scripts.example import daily_percent


FIXTURE = Path(__file__).resolve().parents[1] / "data" / "hourly_transfers.json"


class TransferTests(unittest.TestCase):
    def test_midday_transfers(self):
        data = json.loads(FIXTURE.read_text())
        self.assertEqual(data["opening_equity_cents"], 100000)
        self.assertEqual(data["cases"].keys(), {"deposit", "withdrawal"})
        for name, flow in [("deposit", 10000), ("withdrawal", -10000)]:
            with self.subTest(case=name):
                case = data["cases"][name]
                closes = case["hourly_close_cents"]
                flows = case["hourly_flow_cents"]
                expected = case["expected"]

                # Gain 1%, apply the transfer, then lose 1% on the new balance.
                noon = 101000 + flow
                end = noon * 99 // 100
                self.assertEqual(flows, [0] * 11 + [flow] + [0] * 12)
                self.assertEqual(closes, [100000] * 11 + [noon] + [end] * 12)
                self.assertEqual(expected["ending_equity_cents"], end)

                result = daily_percent([data["opening_equity_cents"]] + closes, flows)
                self.assertEqual(result, Fraction(-1, 100))
                self.assertEqual(result, Fraction(expected["daily_percent"]))
                self.assertIs(result > 0, expected["positive"])


if __name__ == "__main__":
    unittest.main()
