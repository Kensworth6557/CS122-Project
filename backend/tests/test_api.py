"""Route tests with fake upstream APIs. Run from backend/:  python -m unittest discover tests"""

import asyncio
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cache
import main
from clients import finnhub, marketaux, twelvedata
from clients.errors import ApiError
from data_analysis import build_briefing
from fastapi.testclient import TestClient

QUOTE = {"c": 200, "d": 1, "dp": 0.5, "h": 1, "l": 1, "o": 1, "pc": 1, "t": 1}
PROFILE = {"name": "Apple Inc."}
METRICS = {
    "metric": {
        "peTTM": 20,
        "psTTM": 3,
        "netProfitMarginTTM": 25,
        "revenueGrowthTTMYoy": 12,
        "beta": 1.0,
    }
}


def article(uuid, score, entity_type="equity", symbol="AAPL", country="us"):
    return {
        "uuid": uuid,
        "title": f"title {uuid}",
        "description": f"why {uuid}",
        "source": "example.com",
        "published_at": "2026-12-02T04:38:19.000000Z",
        "entities": [
            {
                "symbol": symbol,
                "type": entity_type,
                "country": country,
                "sentiment_score": score,
                "match_score": 30,
            }
        ],
    }


class Briefing(unittest.TestCase):
    def test_shape_and_sentiment(self):
        pages = [
            {"data": [article("a", 0.6), article("b", -0.5)]},
            {"data": [article("a", 0.6), article("c", 0.0, "index", "^GSPC")]},
        ]
        result = build_briefing(pages, today=date(2026, 12, 2))
        self.assertEqual(result["date"], "2026-12-02")
        self.assertEqual([t["id"] for t in result["takeaways"]], ["a", "b", "c"])
        self.assertEqual(
            [t["sentiment"] for t in result["takeaways"]],
            ["bullish", "bearish", "neutral"],
        )
        self.assertEqual(result["takeaways"][0]["whyItMatters"], "why a")
        self.assertEqual(result["takeaways"][0]["tickers"], ["AAPL"])
        self.assertEqual(result["takeaways"][2]["tickers"], [])  # not an equity
        self.assertIn("1 bullish, 1 bearish, 1 neutral", result["summary"])

    def test_only_us_stocks_are_linked(self):
        foreign = article("f", 0.5, symbol="7203.T", country="jp")
        takeaway = build_briefing({"data": [foreign]})["takeaways"][0]
        self.assertEqual(takeaway["tickers"], [])
        self.assertEqual(takeaway["sentiment"], "bullish")  # story is still shown

    def test_symbol_list_decides_tickers(self):
        story = {
            "uuid": "p",
            "title": "Public Storage",
            "entities": [
                {"symbol": s, "type": "equity", "country": c, "sentiment_score": 0.2}
                for s, c in [
                    ("PSA", "us"),
                    ("PSA-PP", "us"),  # share class Finnhub names differently
                    ("0S6.DE", "us"),  # Frankfurt listing of a US company
                    ("BABA", "cn"),  # foreign company, but listed in the US
                ]
            ],
        }
        known = frozenset({"PSA", "BABA", "AAPL"})
        takeaway = build_briefing({"data": [story]}, known_symbols=known)["takeaways"][0]
        self.assertEqual(takeaway["tickers"], ["PSA", "BABA"])

    def test_without_symbol_list_falls_back_to_country(self):
        story = {
            "uuid": "p",
            "title": "t",
            "entities": [
                {"symbol": "PSA", "type": "equity", "country": "us"},
                {"symbol": "7203.T", "type": "equity", "country": "jp"},
            ],
        }
        takeaway = build_briefing({"data": [story]}, known_symbols=None)["takeaways"][0]
        self.assertEqual(takeaway["tickers"], ["PSA"])

    def test_sp500_section(self):
        news = {"data": [article("s1", 0.6, "index", "^GSPC"), article("s2", 0.2, "etf", "SPY")]}
        section = build_briefing(None, sp500_response=news)["sp500"]
        self.assertEqual(section["sentiment"], "bullish")
        self.assertEqual([item["id"] for item in section["news"]], ["s1", "s2"])
        quiet = build_briefing(None, sp500_response={"data": []})["sp500"]
        self.assertEqual(quiet, {"sentiment": None, "news": []})
        self.assertIsNone(build_briefing(None)["sp500"])  # news unavailable

    def test_limit_and_empty(self):
        many = {"data": [article(str(i), 0.5) for i in range(30)]}
        self.assertEqual(len(build_briefing(many)["takeaways"]), 10)
        empty = build_briefing(None)
        self.assertEqual(empty["takeaways"], [])
        self.assertIn("No market stories", empty["summary"])


class Routes(unittest.TestCase):
    def setUp(self):
        cache.clear()
        self.client = TestClient(main.app)
        self.patches = {
            "quote": patch.object(finnhub, "get_quote", AsyncMock(return_value=QUOTE)),
            "profile": patch.object(finnhub, "get_profile", AsyncMock(return_value=PROFILE)),
            "metrics": patch.object(finnhub, "get_metrics", AsyncMock(return_value=METRICS)),
            "news": patch.object(
                marketaux, "get_news", AsyncMock(return_value={"data": [article("n1", 0.4)]})
            ),
            "symbols": patch.object(
                finnhub,
                "get_us_symbols",
                AsyncMock(return_value=[{"symbol": "AAPL"}, {"symbol": "MSFT"}]),
            ),
        }
        self.mocks = {name: p.start() for name, p in self.patches.items()}
        self.addCleanup(lambda: [p.stop() for p in self.patches.values()])

    def test_briefing_uses_symbol_list(self):
        self.mocks["news"].return_value = {
            "data": [article("a", 0.5, symbol="AAPL"), article("b", 0.5, symbol="PSA-PP")]
        }
        takeaways = self.client.get("/api/briefing").json()["takeaways"]
        self.assertEqual([t["tickers"] for t in takeaways], [["AAPL"], []])
        self.client.get("/api/briefing")
        self.assertEqual(self.mocks["symbols"].await_count, 1)  # cached

    def test_briefing_survives_symbol_list_failure(self):
        for failure in (ApiError("down", 500), None):
            cache.clear()
            if failure:
                self.mocks["symbols"].side_effect = failure
            else:
                self.mocks["symbols"].side_effect = None
                self.mocks["symbols"].return_value = []  # empty list is a failure too
            self.mocks["news"].return_value = {"data": [article("a", 0.5, symbol="AAPL")]}
            response = self.client.get("/api/briefing")
            self.assertEqual(response.status_code, 200)
            # Falls back to the country check, so the US ticker is kept.
            self.assertEqual(response.json()["takeaways"][0]["tickers"], ["AAPL"])

    def test_stock(self):
        response = self.client.get("/api/stocks/aapl")
        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(body["ticker"], "AAPL")
        self.assertEqual(body["name"], "Apple Inc.")
        self.assertEqual(body["price"], 200)
        self.assertAlmostEqual(body["metrics"]["profitability"]["netMargin"], 0.25)
        self.assertEqual(body["news"][0]["sentiment"], "bullish")
        self.mocks["news"].assert_awaited_once_with(
            ["AAPL"], min_match_score=marketaux.STOCK_NEWS_MIN_MATCH_SCORE
        )

    def test_unknown_ticker_is_404(self):
        self.mocks["quote"].return_value = {"c": 0, "dp": None}
        self.mocks["profile"].return_value = {}
        self.mocks["metrics"].return_value = {"metric": {}, "series": {}}
        self.assertEqual(self.client.get("/api/stocks/ZZZZ").status_code, 404)
        self.mocks["news"].assert_not_awaited()  # no quota spent on typos

    def test_bad_ticker_never_reaches_upstream(self):
        for bad in ("a b", "x" * 11, "A%2FB", "<script>"):
            self.assertEqual(self.client.get(f"/api/stocks/{bad}").status_code, 404)
        self.mocks["quote"].assert_not_awaited()

    def test_news_can_be_skipped(self):
        body = self.client.get("/api/stocks/AAPL?news=false").json()
        self.assertEqual(body["news"], [])
        self.mocks["news"].assert_not_awaited()

    def test_news_failure_does_not_fail_the_stock(self):
        self.mocks["news"].side_effect = ApiError("Marketaux request failed: HTTP 402", 402)
        response = self.client.get("/api/stocks/AAPL")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["news"], [])

    def test_upstream_errors(self):
        self.mocks["quote"].side_effect = ApiError("Finnhub request failed: HTTP 429", 429)
        self.assertEqual(self.client.get("/api/stocks/AAPL").status_code, 503)
        cache.clear()
        self.mocks["quote"].side_effect = ApiError("Finnhub request failed: HTTP 500", 500)
        response = self.client.get("/api/stocks/AAPL")
        self.assertEqual(response.status_code, 502)
        self.assertNotIn("key", response.text.lower().replace("api key is not set", ""))

    def test_cached_between_requests(self):
        self.client.get("/api/stocks/AAPL")
        self.client.get("/api/stocks/AAPL")
        self.assertEqual(self.mocks["quote"].await_count, 1)
        self.assertEqual(self.mocks["news"].await_count, 1)

    def test_failures_are_not_cached(self):
        self.mocks["quote"].side_effect = ApiError("down", 500)
        self.assertEqual(self.client.get("/api/stocks/AAPL").status_code, 502)
        self.mocks["quote"].side_effect = None
        self.assertEqual(self.client.get("/api/stocks/AAPL").status_code, 200)

    def test_market_endpoints_share_one_fetch(self):
        self.mocks["news"].return_value = {"data": [article("m1", 0.6), article("m2", -0.6)]}
        briefing = self.client.get("/api/briefing").json()
        sentiment = self.client.get("/api/market-sentiment").json()
        self.assertEqual(len(briefing["takeaways"]), 2)
        self.assertEqual(sentiment["counts"], {"bullish": 1, "bearish": 1, "neutral": 0})
        # 3 market pages and 1 S&P 500 request, each fetched once. The fake
        # returns the same articles for every page, which must not be double counted.
        self.assertEqual(self.mocks["news"].await_count, main.MARKET_NEWS_PAGES + 1)
        market_calls = [c for c in self.mocks["news"].await_args_list if not c.args]
        self.assertEqual(len(market_calls), main.MARKET_NEWS_PAGES)
        self.assertTrue(all(c.kwargs["require_entities"] for c in market_calls))


HISTORY = {
    "meta": {"symbol": "AAPL", "interval": "1day"},
    "values": [
        {"datetime": "2026-12-02", "close": "352.10000"},
        {"datetime": "2026-12-01", "close": "351.19000"},
        {"datetime": "2026-12-01", "close": "351.19000"},  # duplicate
        {"datetime": "bad", "close": "1"},
        {"datetime": "2026-11-28", "close": None},
    ],
    "status": "ok",
}


class History(unittest.TestCase):
    def setUp(self):
        cache.clear()
        self.client = TestClient(main.app)
        patcher = patch.object(
            twelvedata, "get_daily_history", AsyncMock(return_value=HISTORY)
        )
        self.mock = patcher.start()
        self.addCleanup(patcher.stop)

    def test_points_sorted_and_cleaned(self):
        response = self.client.get("/api/stocks/aapl/history")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "ticker": "AAPL",
                "points": [
                    {"date": "2026-12-01", "close": 351.19},
                    {"date": "2026-12-02", "close": 352.1},
                ],
            },
        )
        symbol, start = self.mock.await_args.args
        self.assertEqual(symbol, "AAPL")
        self.assertGreaterEqual((date.today() - start).days, 5 * 365)

    def test_cached(self):
        self.client.get("/api/stocks/AAPL/history")
        self.client.get("/api/stocks/AAPL/history")
        self.assertEqual(self.mock.await_count, 1)

    def test_unknown_symbol_is_404(self):
        for code in (400, 404):
            cache.clear()
            self.mock.side_effect = ApiError("Twelve Data request failed", code)
            response = self.client.get("/api/stocks/ZZZZ/history")
            self.assertEqual(response.status_code, 404)

    def test_empty_is_404_and_rate_limit_is_503(self):
        self.mock.return_value = {"values": [], "status": "ok"}
        self.assertEqual(self.client.get("/api/stocks/AAPL/history").status_code, 404)
        cache.clear()
        self.mock.side_effect = ApiError("Twelve Data request failed", 429)
        self.assertEqual(self.client.get("/api/stocks/AAPL/history").status_code, 503)

    def test_bad_ticker(self):
        self.assertEqual(self.client.get("/api/stocks/a%20b/history").status_code, 404)
        self.mock.assert_not_awaited()


class TwelveDataClient(unittest.TestCase):
    """The real client against a fake transport: nothing is sent."""

    def run_with(self, handler):
        import httpx

        real = httpx.AsyncClient
        seen = []

        def record(request):
            seen.append(request)
            return handler(request)

        with patch.dict("os.environ", {"TWELVEDATA_API_KEY": "FAKE-TD-KEY"}), patch.object(
            httpx,
            "AsyncClient",
            lambda **kw: real(transport=httpx.MockTransport(record), **kw),
        ):
            try:
                return asyncio.run(
                    twelvedata.get_daily_history("AAPL", date(2021, 12, 1))
                ), seen
            except ApiError as error:
                return error, seen

    def test_request(self):
        import httpx

        result, seen = self.run_with(lambda r: httpx.Response(200, json=HISTORY))
        self.assertEqual(result, HISTORY)
        request = seen[0]
        self.assertEqual(request.headers["Authorization"], "apikey FAKE-TD-KEY")
        self.assertNotIn("FAKE-TD-KEY", str(request.url))
        self.assertEqual(
            dict(request.url.params),
            {
                "symbol": "AAPL",
                "interval": "1day",
                "start_date": "2021-12-01",
                "order": "asc",
                "outputsize": "5000",
            },
        )

    def test_error_body_with_http_200(self):
        import httpx

        body = {"code": 404, "message": "symbol not found", "status": "error"}
        error, _ = self.run_with(lambda r: httpx.Response(200, json=body))
        self.assertIsInstance(error, ApiError)
        self.assertEqual(error.status_code, 404)
        self.assertNotIn("FAKE-TD-KEY", str(error))

    def test_http_error(self):
        import httpx

        error, _ = self.run_with(lambda r: httpx.Response(429, json={}))
        self.assertIsInstance(error, ApiError)
        self.assertEqual(error.status_code, 429)


class SymbolListRedirect(unittest.TestCase):
    """finnhub.get_us_symbols against a fake transport: nothing is sent."""

    def run_with(self, location):
        import httpx

        real = httpx.AsyncClient
        seen = []

        def handler(request):
            seen.append(request)
            if request.url.host == "finnhub.io":
                return httpx.Response(302, headers={"location": location})
            return httpx.Response(200, json=[{"symbol": "AAPL"}])

        with patch.dict("os.environ", {"FINNHUB_API_KEY": "FAKE-FH-KEY"}), patch.object(
            httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw)
        ):
            try:
                return asyncio.run(finnhub.get_us_symbols()), seen
            except ApiError as error:
                return error, seen

    def test_follows_finnhub_redirect_without_key(self):
        result, seen = self.run_with("https://static2.finnhub.io/file/USf.json?Authorization=signed")
        self.assertEqual(result, [{"symbol": "AAPL"}])
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[0].headers["X-Finnhub-Token"], "FAKE-FH-KEY")
        self.assertNotIn("X-Finnhub-Token", seen[1].headers)

    def test_refuses_other_hosts(self):
        for location in (
            "https://evil.example.com/USf.json",
            "https://finnhub.io.evil.example.com/x",
            "http://static2.finnhub.io/USf.json",  # not https
        ):
            with self.subTest(location=location):
                result, seen = self.run_with(location)
                self.assertIsInstance(result, ApiError)
                self.assertEqual(result.status_code, 302)
                self.assertEqual(len(seen), 1)


class Coalescing(unittest.TestCase):
    def test_simultaneous_requests_share_one_upstream_call(self):
        cache.clear()
        calls = 0

        async def slow():
            nonlocal calls
            calls += 1
            await asyncio.sleep(0.05)
            return "value"

        async def run():
            return await asyncio.gather(*(cache.cached("k", 60, slow) for _ in range(5)))

        self.assertEqual(asyncio.run(run()), ["value"] * 5)
        self.assertEqual(calls, 1)


if __name__ == "__main__":
    unittest.main()
