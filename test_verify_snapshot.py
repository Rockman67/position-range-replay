import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from replay import BASE, HOUR, POOL, QUOTE
from verify_snapshot import historical_request, historical_url, verify_payload


class SnapshotVerificationTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parent / "data/orca-sol-usdc.json"
        self.snapshot = json.loads(path.read_text(encoding="utf-8-sig"))
        rows = [[t, close, high, low, close, 1]
                for t, high, low, close in reversed(self.snapshot["candles"])]
        self.payload = {
            "meta": {"base": {"address": BASE}, "quote": {"address": QUOTE}},
            "data": {"attributes": {"ohlcv_list": rows}},
        }
        self.rows = rows

    def test_exact_window_matches_regardless_of_api_order(self):
        ts = self.rows[-1][0] - HOUR
        self.rows.append([ts, 1, 1, 1, 1, 1])
        self.assertEqual(verify_payload(self.snapshot, self.payload), 168)
        url = urlsplit(historical_url(self.snapshot["closed_through_utc"]))
        self.assertIn(POOL, url.path)
        self.assertEqual(parse_qs(url.query)["before_timestamp"],
                         [str(self.snapshot["closed_through_utc"] - 1)])

    def test_rejects_changed_or_missing_hours(self):
        with self.subTest("changed close"):
            self.rows[0][4] += 0.01
            with self.assertRaisesRegex(ValueError, "differs"):
                verify_payload(self.snapshot, self.payload)
        with self.subTest("missing close"):
            self.rows.pop(0)
            with self.assertRaisesRegex(ValueError, "differs"):
                verify_payload(self.snapshot, self.payload)

    def test_rejects_reversed_mints(self):
        self.payload["meta"] = {"base": {"address": QUOTE}, "quote": {"address": BASE}}
        with self.assertRaisesRegex(ValueError, "mint orientation"):
            verify_payload(self.snapshot, self.payload)

    def test_coingecko_uses_pro_host_and_keeps_key_out_of_url_and_redirect_headers(self):
        cutoff = self.snapshot["closed_through_utc"]
        with patch.dict(os.environ, {"COINGECKO_PRO_API_KEY": "test-only"}, clear=True):
            request = historical_request(cutoff, "coingecko")
            public = historical_request(cutoff, "geckoterminal")
        url = urlsplit(request.full_url)
        self.assertEqual(url.hostname, "pro-api.coingecko.com")
        self.assertTrue(url.path.startswith("/api/v3/onchain/"))
        self.assertNotIn("test-only", request.full_url)
        self.assertNotIn("X-cg-pro-api-key", request.headers)
        self.assertEqual(request.unredirected_hdrs["X-cg-pro-api-key"], "test-only")
        self.assertFalse(public.unredirected_hdrs)

    def test_coingecko_requires_an_explicit_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, "COINGECKO_PRO_API_KEY"):
                historical_request(self.snapshot["closed_through_utc"], "coingecko")


if __name__ == "__main__":
    unittest.main()
