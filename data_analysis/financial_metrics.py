"""Backend-compatible stock analysis helpers.

This module deliberately does not call Finnhub or Marketaux. The asynchronous
clients in ``backend/clients`` own network access. These functions accept the
JSON returned by those clients and produce JSON-safe values for the frontend.
The implementation uses current quote data only; it does not require
historical candles, pandas, numpy, or API tokens.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from math import isfinite
from typing import Any


Number = int | float


def _number(value: Any, default: float | None = None) -> float | None:
    """Return a finite float, or ``default`` for missing/invalid values."""
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result if isfinite(result) else default


def _first(mapping: Mapping[str, Any], *keys: str) -> float | None:
    """Return the first usable numeric field from a mapping."""
    for key in keys:
        value = _number(mapping.get(key))
        if value is not None:
            return value
    return None


def _metric(metrics: Mapping[str, Any], *keys: str) -> float | None:
    """Read a metric using Finnhub's common annual/quarterly/TTM aliases."""
    return _first(metrics, *keys)


def _percent_or_fraction(value: float | None) -> float | None:
    """Normalize percentage values to fractions for the TypeScript model."""
    if value is None:
        return None
    return value / 100 if abs(value) > 1 else value


def _rounded(value: Number | None, digits: int = 4) -> float | None:
    return round(float(value), digits) if value is not None else None


def get_metric_section(metrics_response: Mapping[str, Any] | None) -> dict[str, Any]:
    """Extract Finnhub's ``metric`` object from a metrics response."""
    if not isinstance(metrics_response, Mapping):
        return {}

    metrics = metrics_response.get("metric")

    if isinstance(metrics, Mapping):
        return dict(metrics)

    return dict(metrics_response)


def normalize_quote(
    quote: Mapping[str, Any] | None,
) -> dict[str, float | int | None]:
    """Convert Finnhub quote fields to stable, frontend-friendly names."""
    quote = quote if isinstance(quote, Mapping) else {}

    return {
        "price": _number(quote.get("c")),
        "change": _number(quote.get("d")),
        "changePercent": _number(quote.get("dp")),
        "open": _number(quote.get("o")),
        "high": _number(quote.get("h")),
        "low": _number(quote.get("l")),
        "previousClose": _number(quote.get("pc")),
        "timestamp": _number(quote.get("t")),
    }


def calculate_valuation_metrics(
    metrics_response: Mapping[str, Any] | None,
) -> dict[str, float | None]:
    """Extract current valuation ratios from Finnhub metrics."""
    metrics = get_metric_section(metrics_response)

    return {
        "peRatio": _metric(
            metrics,
            "peBasicExclExtraTTM",
            "peNormalizedAnnual",
            "peTTM",
        ),
        "priceToSales": _metric(
            metrics,
            "psTTM",
            "priceSalesTTM",
            "psAnnual",
        ),
        "priceToBook": _metric(
            metrics,
            "pbAnnual",
            "pbQuarterly",
            "pbTTM",
        ),
        "dividendYield": _percent_or_fraction(
            _metric(
                metrics,
                "dividendYieldIndicatedAnnual",
                "dividendYieldTTM",
            )
        ),
    }


def calculate_profitability_metrics(
    metrics_response: Mapping[str, Any] | None,
) -> dict[str, float | None]:
    """Extract current profitability ratios from Finnhub metrics."""
    metrics = get_metric_section(metrics_response)

    return {
        "grossMargin": _percent_or_fraction(
            _metric(metrics, "grossMarginTTM", "grossMarginAnnual")
        ),
        "netMargin": _percent_or_fraction(
            _metric(
                metrics,
                "netProfitMarginTTM",
                "netProfitMarginAnnual",
            )
        ),
        "operatingMargin": _percent_or_fraction(
            _metric(
                metrics,
                "operatingMarginTTM",
                "operatingMarginAnnual",
            )
        ),
        "returnOnAssets": _percent_or_fraction(
            _metric(metrics, "roaTTM", "roaAnnual")
        ),
        "returnOnEquity": _percent_or_fraction(
            _metric(metrics, "roeTTM", "roeAnnual")
        ),
    }


def calculate_growth_metrics(
    metrics_response: Mapping[str, Any] | None,
) -> dict[str, float | None]:
    """Extract current year-over-year growth ratios from Finnhub metrics."""
    metrics = get_metric_section(metrics_response)

    return {
        "revenueGrowth": _percent_or_fraction(
            _metric(
                metrics,
                "revenueGrowthTTMYoy",
                "revenueGrowth5Y",
            )
        ),
        "epsGrowth": _percent_or_fraction(
            _metric(
                metrics,
                "epsGrowthTTMYoy",
                "epsGrowth5Y",
            )
        ),
    }


def calculate_risk_metrics(
    metrics_response: Mapping[str, Any] | None,
) -> dict[str, float | None]:
    """Extract current risk-related ratios from Finnhub metrics."""
    metrics = get_metric_section(metrics_response)

    return {
        "beta": _metric(metrics, "beta", "beta5Y"),
        "debtToEquity": _metric(
            metrics,
            "totalDebtToEquityAnnual",
            "totalDebtToEquityQuarterly",
            "debtEquityRatioAnnual",
        ),
        "52WeekHigh": _metric(metrics, "52WeekHigh"),
        "52WeekLow": _metric(metrics, "52WeekLow"),
    }


def _sentiment_label(score: float | None) -> str:
    if score is None:
        return "neutral"

    if score >= 0.15:
        return "bullish"

    if score <= -0.15:
        return "bearish"

    return "neutral"


def _article_score(article: Mapping[str, Any]) -> float | None:
    scores: list[float] = []

    for entity in article.get("entities", []) or []:
        if isinstance(entity, Mapping):
            score = _number(entity.get("sentiment_score"))

            if score is not None:
                scores.append(score)

    return sum(scores) / len(scores) if scores else None


def normalize_news(
    news_response: Mapping[str, Any] | None,
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Convert Marketaux articles to the frontend's ``NewsItem`` shape."""
    if not isinstance(news_response, Mapping):
        return []

    articles = news_response.get("data", [])

    if not isinstance(articles, Iterable) or isinstance(
        articles,
        (str, bytes),
    ):
        return []

    normalized = []

    for index, article in enumerate(articles):
        if not isinstance(article, Mapping):
            continue

        score = _article_score(article)
        published = str(article.get("published_at", ""))

        normalized.append(
            {
                "id": str(
                    article.get("uuid")
                    or article.get("id")
                    or f"news-{index}"
                ),
                "title": str(
                    article.get("title")
                    or "Untitled article"
                ),
                "source": str(
                    article.get("source")
                    or "Marketaux"
                ),
                "publishedAt": published[:10],
                "sentiment": _sentiment_label(score),
                "url": article.get("url"),
                "sentimentScore": _rounded(score),
            }
        )

        if len(normalized) >= limit:
            break

    return normalized


def calculate_news_sentiment(
    news_items: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """Summarize normalized article sentiment for the dashboard."""
    counts = {
        "bullish": 0,
        "bearish": 0,
        "neutral": 0,
    }

    for item in news_items:
        label = item.get("sentiment", "neutral")

        if label not in counts:
            label = "neutral"

        counts[label] += 1

    if counts["bullish"] > counts["bearish"]:
        overall = "bullish"
    elif counts["bearish"] > counts["bullish"]:
        overall = "bearish"
    else:
        overall = "neutral"

    return {
        "overall": overall,
        "counts": counts,
    }


def calculate_score(
    valuation: Mapping[str, Any],
    profitability: Mapping[str, Any],
    growth: Mapping[str, Any],
    risk: Mapping[str, Any],
) -> int:
    """Create a transparent 0–100 score from available current metrics.

    Missing metrics contribute neither points nor penalties. This is a simple
    educational score, not investment advice.
    """
    score = 50.0

    pe = _number(valuation.get("peRatio"))

    if pe is not None:
        score += (
            10
            if pe <= 20
            else 5
            if pe <= 35
            else -5
            if pe <= 60
            else -10
        )

    ps = _number(valuation.get("priceToSales"))

    if ps is not None:
        score += 5 if ps <= 3 else 2 if ps <= 7 else -3

    net_margin = _number(profitability.get("netMargin"))

    if net_margin is not None:
        score += (
            10
            if net_margin >= 0.20
            else 5
            if net_margin >= 0.10
            else -5
            if net_margin < 0
            else 0
        )

    revenue_growth = _number(growth.get("revenueGrowth"))

    if revenue_growth is not None:
        score += (
            10
            if revenue_growth >= 0.10
            else 5
            if revenue_growth >= 0
            else -5
        )

    beta = _number(risk.get("beta"))

    if beta is not None:
        score += 3 if beta <= 1.2 else -3 if beta >= 2 else 0

    debt_to_equity = _number(risk.get("debtToEquity"))

    if debt_to_equity is not None:
        score += (
            3
            if debt_to_equity <= 1
            else -3
            if debt_to_equity >= 2
            else 0
        )

    return max(0, min(100, round(score)))


def recommendation_for_score(score: int) -> str:
    """Map a score to the frontend's recommendation values."""
    if score >= 70:
        return "buy"

    if score <= 40:
        return "sell"

    return "hold"


def build_stock_response(
    ticker: str,
    quote_response: Mapping[str, Any] | None,
    profile_response: Mapping[str, Any] | None,
    metrics_response: Mapping[str, Any] | None,
    news_response: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the exact JSON shape expected by the React ``Stock`` type."""
    quote = normalize_quote(quote_response)

    valuation = calculate_valuation_metrics(metrics_response)
    profitability = calculate_profitability_metrics(metrics_response)
    growth = calculate_growth_metrics(metrics_response)
    risk = calculate_risk_metrics(metrics_response)

    score = calculate_score(
        valuation,
        profitability,
        growth,
        risk,
    )

    return {
        "ticker": ticker.upper(),
        "name": str(
            (profile_response or {}).get("name")
            or ticker.upper()
        ),
        "price": quote["price"],
        "changePercent": quote["changePercent"],
        "metrics": {
            "valuation": {
                "peRatio": valuation["peRatio"],
                "priceToSales": valuation["priceToSales"],
            },
            "profitability": {
                "grossMargin": profitability["grossMargin"],
                "netMargin": profitability["netMargin"],
            },
            "revenueGrowth": {
                "yearOverYear": growth["revenueGrowth"],
            },
            "risk": {
                "beta": risk["beta"],
                "debtToEquity": risk["debtToEquity"],
            },
        },
        "score": score,
        "recommendation": recommendation_for_score(score),
        "news": normalize_news(news_response),
    }


def build_market_sentiment(
    news_response: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Build the dashboard's market-sentiment response from Marketaux data."""
    return calculate_news_sentiment(
        normalize_news(news_response, limit=100)
    )