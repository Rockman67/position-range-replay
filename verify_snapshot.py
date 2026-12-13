"""Verify the bundled hourly SOL/USDC snapshot against its source history."""

import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from replay import BASE, HOUR, POOL, QUOTE, load_candles, utc


POOL_PATH = f"/networks/solana/pools/{POOL}/ohlcv/hour"
GECKOTERMINAL = "https://api.geckoterminal.com/api/v2" + POOL_PATH
COINGECKO = "https://pro-api.coingecko.com/api/v3/onchain" + POOL_PATH


def historical_url(cutoff, endpoint=GECKOTERMINAL):
    return endpoint + "?" + urlencode({
        "aggregate": 1,
        "limit": 169,
        "currency": "token",
        "token": BASE,
        "before_timestamp": cutoff - 1,
    })


def historical_request(cutoff, provider):
    if provider == "geckoterminal":
        return Request(historical_url(cutoff), headers={"Accept": "application/json;version=20230203"})
    key = os.environ.get("COINGECKO_PRO_API_KEY", "").strip()
    if not key:
        raise ValueError("The CoinGecko provider requires COINGECKO_PRO_API_KEY")
    request = Request(historical_url(cutoff, COINGECKO), headers={"Accept": "application/json"})
    request.add_unredirected_header("X-cg-pro-api-key", key)
    return request


def verify_payload(snapshot, payload):
    expected = load_candles(snapshot)
    meta = payload["meta"]
    if (meta["base"]["address"], meta["quote"]["address"]) != (BASE, QUOTE):
        raise ValueError("Provider returned a different mint orientation")

    cutoff = snapshot["closed_through_utc"]
    first = cutoff - len(expected) * HOUR
    rows = payload["data"]["attributes"]["ohlcv_list"]
    actual = [
        [opened, high, low, close]
        for opened, _, high, low, close, _ in rows
        if first <= opened < cutoff
    ]
    actual.sort(key=lambda row: row[0])
    if actual != snapshot["candles"]:
        raise ValueError("Provider OHLC differs from the archived 168-hour snapshot")
    return len(actual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path,
                        default=Path(__file__).resolve().parent / "data/orca-sol-usdc.json")
    parser.add_argument("--provider", choices=("geckoterminal", "coingecko"), default="geckoterminal")
    args = parser.parse_args()
    try:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8-sig"))
        load_candles(snapshot)
        cutoff = snapshot["closed_through_utc"]
        request = historical_request(cutoff, args.provider)
        with urlopen(request, timeout=15) as response:
            payload = json.load(response)
        count = verify_payload(snapshot, payload)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"Snapshot verification failed: {error}\n")
    print(f"PASS: {count} exact hourly candles through {utc(cutoff)}.")


if __name__ == "__main__":
    main()
