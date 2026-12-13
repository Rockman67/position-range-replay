# Cost sensitivity · Orca SOL/USDC

The replay compares each fixed range with holding its own starting SOL and USDC inventory. The starting value is 1,000 USDC in both scenarios. The history covers 168 hourly closes from 1 December 06:00 UTC to 8 December 05:00 UTC.

| Range, USDC per SOL | Assumed extra LP cost, USDC | Fees needed to match hold, USDC |
|---|---:|---:|
| 69–79 | 0.00 | 73.99 |
| 69–79 | 2.50 | 76.49 |
| 69–79 | 10.00 | 83.99 |
| 55–90 | 0.00 | 42.02 |
| 55–90 | 2.50 | 44.52 |
| 55–90 | 10.00 | 52.02 |

The cost examples are 0, 25 and 100 basis points of the starting value. Each allowance represents a one-time LP cost above the hold reference, such as a swap or execution expense. The replay adds that allowance to the ending value gap. The examples use assumptions for costs and leave realized fee income unestimated.

Run the same calculation below for the wider range using a 10 USDC allowance. The `--out` argument keeps this scenario separate from the included zero-cost example.

```sh
python replay.py --lower 55 --upper 90 --budget-usdc 1000 --modeled-cost-usdc 10 --out output/wide-cost-10
```

Change the range and allowance to reproduce any other row. The output summary reports `fees_needed_to_match_hold_usdc`. [Source dataset](data/orca-sol-usdc.json) · [Method and limitations](README.md)
