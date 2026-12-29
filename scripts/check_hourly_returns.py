"""Check 24-hour compounded returns for synthetic days without external flows."""

import argparse
import json
import re
from decimal import Decimal, Inexact, localcontext
from pathlib import Path


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "hourly_returns.json"


def compound(start, hourly_net_bps):
    if len(hourly_net_bps) != 24 or any(type(b) is not int for b in hourly_net_bps):
        raise ValueError("Expected 24 integer hourly returns in basis points")
    with localcontext() as ctx:
        # Keep every digit of the product, even across 24 nonzero hours.
        ctx.prec = len(start.as_tuple().digits) + sum(
            len(str(abs(10000 + b))) for b in hourly_net_bps
        )
        ctx.traps[Inexact] = True
        end = start
        for bps in hourly_net_bps:
            end *= Decimal(10000 + bps).scaleb(-4)
        return {"ending_equity": format(end.normalize(), "f"), "positive": end > start}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate key {key!r}")
        result[key] = value
    return result


def check(results, expected):
    if not isinstance(results, dict) or results.keys() != expected.keys():
        raise ValueError(f"Expected results for exactly {', '.join(expected)}")
    errors = []
    for name, target in expected.items():
        row = results[name]
        if not isinstance(row, dict) or row.keys() != target.keys():
            errors.append(f"{name} requires ending_equity and positive")
            continue
        amount = row["ending_equity"]
        if (
            not isinstance(amount, str)
            or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", amount)
            or Decimal(amount) != Decimal(target["ending_equity"])
        ):
            errors.append(
                f"{name}.ending_equity expected {target['ending_equity']!r}, got {amount!r}"
            )
        if row["positive"] is not target["positive"]:
            errors.append(
                f"{name}.positive expected {target['positive']}, got {row['positive']!r}"
            )
    if errors:
        raise ValueError("\n".join(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", nargs="?", type=Path, help="Your JSON output to check")
    args = parser.parse_args()
    try:
        data = json.loads(FIXTURE.read_text(), object_pairs_hook=unique_keys)
        if data["external_flows"]:
            raise ValueError("These cases require zero external flows")
        start = Decimal(data["starting_equity"])
        cases = data["cases"]
        expected = {name: case["expected"] for name, case in cases.items()}
        reference = {
            name: compound(start, case["hourly_net_bps"]) for name, case in cases.items()
        }
        check(reference, expected)
        if args.results:
            actual = json.loads(args.results.read_text(), object_pairs_hook=unique_keys)
            check(actual, expected)
            print(f"All {len(cases)} cases passed.")
        else:
            print(json.dumps(expected, indent=2))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
