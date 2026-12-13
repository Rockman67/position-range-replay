"""Build the offline browser demo from the same engine as the CLI."""

import csv
import io
import json
from pathlib import Path

from replay import load_candles, run_replay


def main():
    root = Path(__file__).resolve().parent
    snapshot = json.loads((root / "data/orca-sol-usdc.json").read_text(encoding="utf-8-sig"))
    candles = load_candles(snapshot)
    scenarios = {}
    for key, lower, upper in (("focused", 69, 79), ("wide", 55, 90)):
        summary, ledger = run_replay(candles, lower, upper, 1000, 0)
        csv_text = io.StringIO()
        writer = csv.DictWriter(csv_text, fieldnames=ledger[0])
        writer.writeheader()
        writer.writerows(ledger)
        scenarios[key] = {
            "summary": summary,
            "prices": [row["price_usdc_per_sol"] for row in ledger],
            "csv": csv_text.getvalue(),
        }
    payload = json.dumps(scenarios, allow_nan=False).replace("<", "\\u003c")
    template = (root / "demo-template.html").read_text(encoding="utf-8")
    (root / "demo.html").write_text(template.replace("%%SCENARIOS%%", payload), encoding="utf-8")


if __name__ == "__main__":
    main()
