# Position Range Replay

An offline prototype for comparing a static Orca SOL/USDC concentrated-liquidity position with holding the exact same entry inventory. It shows how much net fee revenue the position would have needed to catch up after a market move.

[Open the offline demo](demo.html) to switch between 69–79 and 55–90 USDC per SOL, view the range against the same price series, and download each hourly ledger.

[69–79 desktop screenshot](screenshots/focused.png) · [55–90 desktop screenshot](screenshots/wide.png) · [Mobile screenshot](screenshots/mobile.png)

## Reproduce

Run locally from this directory with Python 3.10 or later.

```sh
python -m unittest discover -v
python replay.py --lower 69 --upper 79 --budget-usdc 1000 --modeled-cost-usdc 0
python build_demo.py
```

Open the generated `demo.html` in a browser. The bundled snapshot and demo work without a network connection or environment variables.

## How CoinGecko API data is used

The [market snapshot](data/orca-sol-usdc.json) contains 168 consecutive finished one-hour candles fetched from CoinGecko GeckoTerminal. The captured data drives the chart, inventory calculations and exports. To reproduce the exact source window online, run `python verify_snapshot.py`. It checks source mint orientation and every archived candle with a single keyless historical request. The replay and the demo continue to run offline.

With an authorized CoinGecko Analyst key set in the process environment as `COINGECKO_PRO_API_KEY`, `python verify_snapshot.py --provider coingecko` runs the same exact comparison against the documented CoinGecko Pro on-chain endpoint. The credential is sent only in a request header. The archive, HTML and browser demo use the GeckoTerminal sample.

## How Solana is used

The replay validates the exact Solana Orca Whirlpool and its wrapped SOL and USDC mint identities. It opens the position at the first candle's close and measures the next 167 hours. The ledger labels closes below, inside, or at or above the range and counts candles whose extrema extend outside. Hourly candles give no information about the order or duration of intrabar crossings.

## Example

From 1 December 06:00 UTC to 8 December 05:00 UTC, a modeled 1,000 USDC position with limits of 69 and 79 USDC per SOL ended at **824.18 USDC before fees**, against **898.17 USDC** for the same starting assets held untouched. Matching the held inventory would have required **73.99 USDC** in net fees with a zero cost allowance. Of the 167 post-entry closes, 117 were below the range. [Summary](output/summary.json) · [Hourly ledger](output/ledger.csv)

The same budget and window with bounds of 55 and 90 ended at **879.39 USDC before fees** versus **921.41 USDC** for its own matched hold. That scenario needed **42.02 USDC** in fees to match hold and closed outside the range twice. Each scenario uses the starting mix implied by its own bounds.

See [Cost sensitivity](cost-sensitivity.md) for both ranges with 0, 25 and 100 basis points of assumed extra one-time LP costs.

The continuous curve model compounds no fees, uses no rebalancing and records no trades. Inputs represent idealized price limits. Tick rounding, realized fee allocation, incentives, taxes and trade execution are outside this prototype. Any visit beyond a price bound is inferred only from that candle's published extrema. The report states fees needed to match the reference and leaves fees actually earned unspecified.

Thirteen tests cover entry sizing, same-inventory reference, boundaries, simulated crossings of both limits, bad inputs, market data gaps, source mismatch handling and request routing. The continuous amounts were separately checked against the workspace Orca Q64.64 implementation at five ticks below, at, inside and above the limits. Both token amounts agreed to one atomic unit in all ten comparisons.

On 10 December 2026, offline Chrome reproduced both sets of rounded card values and both 168-row CSVs. The 390 px mobile viewport had no horizontal overflow. The browser recorded zero HTTP requests and zero page errors while using the demo.

[CoinGecko OHLCV reference](https://docs.coingecko.com/reference/pool-ohlcv-contract-address) · [Orca core math reference](https://github.com/orca-so/whirlpools/tree/3b47341e16110ba015ca0acf06a53c0fa12e49f3/rust-sdk/core)
