"""Run from backend/:  python -m unittest discover tests"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from data_analysis import build_market_sentiment, build_stock_response
from data_analysis.financial_metrics import (
    calculate_growth_metrics,
    calculate_profitability_metrics,
    calculate_risk_metrics,
    calculate_score,
    recommendation_for_score,
)


def metrics(**values):
    return {"metric": values}


def article(uuid, score):
    return {"uuid": uuid, "title": uuid, "entities": [{"sentiment_score": score}]}


class PercentConversion(unittest.TestCase):
    def test_always_divides_by_100(self):
        for raw, expected in [(0.5, 0.005), (5, 0.05), (50, 0.5), (-2, -0.02)]:
            with self.subTest(raw=raw):
                m = metrics(netProfitMarginTTM=raw, revenueGrowthTTMYoy=raw)
                self.assertAlmostEqual(
                    calculate_profitability_metrics(m)["netMargin"], expected
                )
                self.assertAlmostEqual(
                    calculate_growth_metrics(m)["revenueGrowth"], expected
                )


class GrowthFallback(unittest.TestCase):
    def test_five_year_average_is_not_used_as_yoy(self):
        growth = calculate_growth_metrics(
            metrics(revenueGrowth5Y=12, epsGrowth5Y=9)
        )
        self.assertIsNone(growth["revenueGrowth"])
        self.assertIsNone(growth["epsGrowth"])


class DebtToEquity(unittest.TestCase):
    def test_slash_key(self):
        risk = calculate_risk_metrics(metrics(**{"totalDebt/totalEquityAnnual": 1.5}))
        self.assertEqual(risk["debtToEquity"], 1.5)


class UnknownTicker(unittest.TestCase):
    def test_empty_finnhub_data_is_not_found(self):
        quote = {"c": 0, "d": None, "dp": None, "h": 0, "l": 0, "o": 0, "pc": 0, "t": 0}
        self.assertIsNone(
            build_stock_response("zzzz", quote, {}, {"metric": {}, "series": {}})
        )

    def test_missing_responses_are_not_found(self):
        self.assertIsNone(build_stock_response("zzzz", None, None, None))

    def test_known_stock_with_price_only_is_kept(self):
        stock = build_stock_response("abc", {"c": 12.5, "dp": 1.0}, {}, {})
        self.assertEqual(stock["price"], 12.5)
        self.assertIsNone(stock["score"])


class Score(unittest.TestCase):
    def test_no_data_means_no_score_or_recommendation(self):
        self.assertIsNone(calculate_score({}, {}, {}, {}))
        self.assertIsNone(recommendation_for_score(None))

    def test_too_little_data_means_no_score(self):
        self.assertIsNone(calculate_score({"peRatio": 10}, {}, {}, {"beta": 1}))

    def test_enough_data_gives_score(self):
        score = calculate_score(
            {"peRatio": 15, "priceToSales": 2},
            {"netMargin": 0.25},
            {"revenueGrowth": 0.2},
            {"beta": 1.0, "debtToEquity": 0.5},
        )
        self.assertEqual(score, 91)  # 50 + 10 + 5 + 10 + 10 + 3 + 3
        self.assertEqual(recommendation_for_score(score), "buy")

    def test_full_response_shape(self):
        stock = build_stock_response(
            "aapl",
            {"c": 200, "dp": 0.8},
            {"name": "Apple Inc"},
            metrics(
                peTTM=30,
                psTTM=7.5,
                netProfitMarginTTM=25,
                grossMarginTTM=45,
                revenueGrowthTTMYoy=6,
                beta=1.2,
            ),
        )
        self.assertEqual(stock["ticker"], "AAPL")
        self.assertAlmostEqual(stock["metrics"]["profitability"]["netMargin"], 0.25)
        self.assertAlmostEqual(stock["metrics"]["revenueGrowth"]["yearOverYear"], 0.06)
        self.assertIsNone(stock["metrics"]["risk"]["debtToEquity"])
        self.assertIsInstance(stock["score"], int)


class MarketSentiment(unittest.TestCase):
    def test_counts_all_articles_not_just_three(self):
        news = {"data": [article(str(i), 0.5) for i in range(10)]}
        result = build_market_sentiment(news)
        self.assertEqual(result["counts"]["bullish"], 10)
        self.assertEqual(result["overall"], "bullish")

    def test_combines_pages_and_removes_duplicates(self):
        page1 = {"data": [article("a", 0.6), article("b", -0.4)]}
        page2 = {"data": [article("b", -0.4), article("c", -0.5)]}
        result = build_market_sentiment([page1, page2])
        self.assertEqual(result["counts"], {"bullish": 1, "bearish": 2, "neutral": 0})
        self.assertEqual(result["overall"], "bearish")

    def test_missing_input(self):
        empty = {"overall": "neutral", "counts": {"bullish": 0, "bearish": 0, "neutral": 0}}
        self.assertEqual(build_market_sentiment(None), empty)
        self.assertEqual(build_market_sentiment([None, {}]), empty)


if __name__ == "__main__":
    unittest.main()
