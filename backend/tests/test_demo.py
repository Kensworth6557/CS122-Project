"""Demo mode. Run from backend/:  python -m unittest discover tests"""

import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cache
import main
from clients import finnhub, marketaux, twelvedata
from demo.data import AS_OF, COMPANIES, FUNDS
from fastapi.testclient import TestClient

DEMO = {"X-Demo-Mode": "1"}


class DemoMode(unittest.TestCase):
    def setUp(self):
        cache.clear()
        self.client = TestClient(main.app)
        # Any call to a real API client fails the test.
        self.real = [
            patch.object(module, name, AsyncMock(side_effect=AssertionError(name)))
            for module, names in (
                (finnhub, ["get_quote", "get_profile", "get_metrics", "get_us_symbols"]),
                (marketaux, ["get_news"]),
                (twelvedata, ["get_daily_history"]),
            )
            for name in names
        ]
        for p in self.real:
            p.start()
        self.addCleanup(lambda: [p.stop() for p in self.real])

    def get(self, path):
        response = self.client.get(path, headers=DEMO)
        return response.status_code, response.json()

    def test_every_demo_stock(self):
        for ticker in COMPANIES:
            with self.subTest(ticker=ticker):
                status, stock = self.get(f"/api/stocks/{ticker.lower()}")
                self.assertEqual(status, 200)
                self.assertEqual(stock["name"], COMPANIES[ticker]["name"])
                self.assertGreater(stock["price"], 0)
                self.assertIsInstance(stock["score"], int)
                self.assertIn(stock["recommendation"], ("buy", "hold", "sell"))
                self.assertTrue(stock["news"], "every demo company has a story")
                self.assertTrue(
                    all(item["sentiment"] in ("bullish", "bearish", "neutral") for item in stock["news"])
                )

    def test_snapshot_matches_the_real_close(self):
        _, apple = self.get("/api/stocks/AAPL?news=false")
        self.assertEqual(apple["price"], 345.87)
        self.assertAlmostEqual(apple["changePercent"], -0.28, places=2)
        _, nvidia = self.get("/api/stocks/NVDA?news=false")
        self.assertEqual(nvidia["price"], 138.81)
        self.assertAlmostEqual(nvidia["changePercent"], -7.81, places=2)

    def test_past_year_spans_the_real_52_week_range(self):
        for ticker, company in {**COMPANIES, **FUNDS}.items():
            with self.subTest(ticker=ticker):
                points = self.get(f"/api/stocks/{ticker}/history")[1]["points"]
                cutoff = AS_OF.replace(year=AS_OF.year - 1).isoformat()
                year = [p["close"] for p in points if p["date"] >= cutoff]
                self.assertEqual((min(year), max(year)), company["range_52w"])

    def test_quote_matches_chart(self):
        _, stock = self.get("/api/stocks/AAPL?news=false")
        status, history = self.get("/api/stocks/AAPL/history")
        self.assertEqual(status, 200)
        self.assertEqual(history["points"][-1], {"date": AS_OF.isoformat(), "close": stock["price"]})
        first = date.fromisoformat(history["points"][0]["date"])
        self.assertGreaterEqual((date.today() - first).days, 5 * 365)

    def test_history_is_repeatable(self):
        first = self.get("/api/stocks/NVDA/history")[1]
        cache.clear()
        self.assertEqual(self.get("/api/stocks/NVDA/history")[1], first)

    def test_spy_history_for_the_sp500_chart(self):
        status, history = self.get("/api/stocks/SPY/history")
        self.assertEqual(status, 200)
        self.assertEqual(history["points"][-2:], [
            {"date": "2026-12-03", "close": 739.18},
            {"date": AS_OF.isoformat(), "close": 728.08},
        ])
        # A fund, not a company: no stock page.
        self.assertEqual(self.get("/api/stocks/SPY")[0], 404)

    def test_unknown_ticker(self):
        self.assertEqual(self.get("/api/stocks/IBM")[0], 404)
        self.assertEqual(self.get("/api/stocks/IBM/history")[0], 404)

    def test_briefing_and_sentiment(self):
        status, briefing = self.get("/api/briefing")
        self.assertEqual(status, 200)
        self.assertEqual(briefing["date"], date.today().isoformat())
        self.assertEqual(len(briefing["takeaways"]), 9)
        tickers = {t for item in briefing["takeaways"] for t in item["tickers"]}
        self.assertTrue(tickers <= set(COMPANIES))
        self.assertTrue(all(item["url"].startswith("https://") for item in briefing["takeaways"]))
        self.assertEqual(briefing["sp500"]["sentiment"], "bearish")
        self.assertEqual(len(briefing["sp500"]["news"]), 3)
        status, sentiment = self.get("/api/market-sentiment")
        self.assertEqual(status, 200)
        self.assertEqual(sum(sentiment["counts"].values()), 9)

    def test_live_and_demo_do_not_share_cache(self):
        self.get("/api/stocks/AAPL?news=false")
        for p in self.real:
            p.stop()
        with patch.object(finnhub, "get_quote", AsyncMock(return_value={"c": 0})) as quote, patch.object(
            finnhub, "get_profile", AsyncMock(return_value={})
        ), patch.object(finnhub, "get_metrics", AsyncMock(return_value={"metric": {}})):
            # Without the header the live clients are used, not the cached demo result.
            self.assertEqual(self.client.get("/api/stocks/AAPL?news=false").status_code, 404)
            quote.assert_awaited_once()
        for p in self.real:
            p.start()

    def test_header_must_be_exactly_1(self):
        self.assertIs(main.get_sources("1"), main.DEMO)
        for value in (None, "0", "true", ""):
            self.assertIs(main.get_sources(value), main.LIVE)


if __name__ == "__main__":
    unittest.main()
