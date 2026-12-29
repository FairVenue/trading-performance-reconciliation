# Trading Performance Reconciliation for AI agents

Compare a synthetic fill ledger with leaderboard volumes and account return.

[Hourly return regression tests](#hourly-return-regression-tests) · [Skill instructions](SKILL.md) · [Python example](scripts/example.py) · [Tests](tests/)

## Install

```sh
npx skills add FairVenue/trading-performance-reconciliation
```

## Ask your agent

> Use `$trading-performance-reconciliation`. Check the synthetic ledger against a leaderboard showing $200 in maker volume, $100 in taker volume and a +0.50% daily return. Which number differs?

## Hourly return regression tests

Start with 1,000 mock USDC, lose 10%, then gain 11.10%. You finish with 999.90 mock USDC because the gain applies to the remaining 900. Adding the two rates would show a gain. The [five JSON cases](fixtures/hourly_returns.json) also catch rounding errors close to break-even.

Each synthetic day has 24 net hourly returns in basis points (bps) and no deposits or withdrawals. Hours 3–24 are flat. For each hour, multiply the current equity by `1 + bps / 10000`. Set `positive` to `ending_equity > starting_equity` before rounding for display.

| Case | Hour 1 (bps) | Hour 2 (bps) | Ending equity (mock USDC) | Positive |
| --- | ---: | ---: | ---: | --- |
| `partial_recovery` | -1000 | 1110 | 999.90 | false |
| `full_recovery` | -1000 | 1120 | 1000.80 | true |
| `small_gain` | -99 | 100 | 1000.001 | true |
| `small_loss` | -1 | 1 | 999.99999 | false |
| `flat` | 0 | 0 | 1000 | false |

From the repository root, run the [offline checker](scripts/check_hourly_returns.py) with Python 3.10+ and the standard library. It verifies all five cases with `Decimal` and prints the expected JSON.

```sh
python3 scripts/check_hourly_returns.py
```

Run your implementation on the same inputs. Save its five results in `results.json` using the printed format, keyed by case name. Use a decimal string for `ending_equity` and a JSON boolean for `positive`. The checker accepts trailing zeros and exits with a nonzero status on any mismatch.

```sh
python3 scripts/check_hourly_returns.py results.json
```

These cases test arithmetic only. They do not determine live scores or event eligibility.

## Worked example

The two unique finalized fills total $200 as maker and $101 as taker. The reported taker volume is $1 lower. Starting equity is $1,000. The first hour closes at $1,105 including a $100 deposit at the end of that hour. With flat returns afterward, the flow-adjusted daily return is +0.50%. The exercise uses synthetic timing assumptions.

## Reproduce the calculation

Use Python 3.10 or later. This example runs offline with synthetic data and the Python standard library. It requires no API keys and submits no orders.

```sh
git clone https://github.com/FairVenue/trading-performance-reconciliation.git
cd trading-performance-reconciliation
python3 scripts/example.py
python3 -m unittest discover -s tests -v
```

[Browse all FairVenue trading skills](https://github.com/FairVenue/trading-skills) · [FairVenue Agent Kit](https://github.com/FairVenue/fairvenue-agent-kit)
