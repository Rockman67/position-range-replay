"""Replay an idealized Orca SOL/USDC range against its entry token mix."""

import argparse
import csv
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite, sqrt
from pathlib import Path


BASE = "So11111111111111111111111111111111111111112"
QUOTE = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
POOL = "Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE"
HOUR = 3600


@dataclass(frozen=True)
class Candle:
    opened: int
    high: float
    low: float
    close: float


def utc(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat().replace("+00:00", "Z")


def load_candles(snapshot):
    if (snapshot["network"], snapshot["pool"], snapshot["base_mint"], snapshot["quote_mint"]) != (
        "solana", POOL, BASE, QUOTE
    ):
        raise ValueError("Expected the exact Solana Orca WSOL/USDC pool and mint orientation")
    if snapshot["columns"] != ["hour_open_unix_sec", "high", "low", "close"]:
        raise ValueError("Unexpected candle columns")
    candles = [Candle(*row) for row in snapshot["candles"]]
    if len(candles) != 168:
        raise ValueError("Expected exactly 168 complete hourly bars")
    cutoff = snapshot["closed_through_utc"]
    for i, bar in enumerate(candles):
        if type(bar.opened) is not int or bar.opened != cutoff - (len(candles) - i) * HOUR:
            raise ValueError("Hourly bars must be contiguous and end at the closed UTC cutoff")
        if not all(isfinite(x) for x in (bar.high, bar.low, bar.close)) or not 0 < bar.low <= bar.close <= bar.high:
            raise ValueError("Invalid hourly high, low or close")
    return candles


def inventory_per_unit(price, lower, upper):
    lo, hi = sqrt(lower), sqrt(upper)
    active = min(hi, max(lo, sqrt(price)))
    return (hi - active) / (active * hi), active - lo


def run_replay(candles, lower, upper, budget, modeled_cost):
    if not all(isfinite(value) for value in (lower, upper, budget, modeled_cost)):
        raise ValueError("Range, budget and fee allowance must be finite")
    entry = candles[0].close
    if not 0 < lower < entry < upper:
        raise ValueError("The entry close must be strictly inside the positive LP range")
    if budget <= 0 or modeled_cost < 0:
        raise ValueError("Budget must be positive and modeled cost cannot be negative")
    initial_base, initial_quote = inventory_per_unit(entry, lower, upper)
    liquidity = budget / (initial_base * entry + initial_quote)
    initial_base, initial_quote = liquidity * initial_base, liquidity * initial_quote
    ledger = []
    for bar in candles:
        base, quote = inventory_per_unit(bar.close, lower, upper)
        base, quote = liquidity * base, liquidity * quote
        lp_value = base * bar.close + quote
        hold_value = initial_base * bar.close + initial_quote
        ledger.append({
            "close_utc": utc(bar.opened + HOUR),
            "price_usdc_per_sol": bar.close,
            "base_sol": base,
            "quote_usdc": quote,
            "lp_usdc_ex_fees": lp_value,
            "hold_usdc": hold_value,
            "range_at_close": "BELOW" if bar.close < lower else "ABOVE" if bar.close >= upper else "IN",
            "candle_extends_outside": bar.low < lower or bar.high >= upper,
        })
    remaining = ledger[1:]
    final = ledger[-1]
    gap = final["hold_usdc"] - final["lp_usdc_ex_fees"]
    return {
        "start_utc": ledger[0]["close_utc"],
        "end_utc": final["close_utc"],
        "complete_bars": len(candles),
        "elapsed_hours": len(remaining),
        "entry_budget_usdc": budget,
        "initial_sol": initial_base,
        "initial_usdc": initial_quote,
        "lower_usdc_per_sol": lower,
        "upper_usdc_per_sol": upper,
        "end_lp_usdc_ex_fees": final["lp_usdc_ex_fees"],
        "end_hold_usdc": final["hold_usdc"],
        "end_gap_usdc_ex_fees": gap,
        "modeled_total_cost_usdc": modeled_cost,
        "fees_needed_to_match_hold_usdc": max(0.0, gap + modeled_cost),
        "below_at_close_hours": sum(row["range_at_close"] == "BELOW" for row in remaining),
        "above_at_close_hours": sum(row["range_at_close"] == "ABOVE" for row in remaining),
        "candles_with_extrema_outside": sum(row["candle_extends_outside"] for row in remaining),
        "fees_earned_usdc": None,
    }, ledger


def main():
    root = Path(__file__).resolve().parent
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--snapshot", type=Path, default=root / "data/orca-sol-usdc.json")
    cli.add_argument("--lower", type=float, default=69)
    cli.add_argument("--upper", type=float, default=79)
    cli.add_argument("--budget-usdc", type=float, default=1000)
    cli.add_argument("--modeled-cost-usdc", type=float, default=0)
    cli.add_argument("--out", type=Path, default=root / "output")
    args = cli.parse_args()
    snapshot = json.loads(args.snapshot.read_text(encoding="utf-8-sig"))
    candles = load_candles(snapshot)
    summary, ledger = run_replay(candles, args.lower, args.upper, args.budget_usdc, args.modeled_cost_usdc)
    summary["source"] = snapshot["source"]
    args.out.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(summary, indent=2, allow_nan=False)
    (args.out / "summary.json").write_text(encoded + "\n", encoding="utf-8")
    with (args.out / "ledger.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=ledger[0])
        writer.writeheader()
        writer.writerows(ledger)
    print(encoded)


if __name__ == "__main__":
    main()
