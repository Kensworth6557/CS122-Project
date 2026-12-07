"""Backend-compatible stock analysis helpers.

This module deliberately does not call Finnhub or Marketaux. The asynchronous
clients in ``backend/clients`` own network access. These functions accept the
JSON returned by those clients and produce JSON-safe values for the frontend.
The implementation uses current quote data only; it does not require
historical candles, pandas, numpy, or API tokens.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from datetime import date
from math import isfinite
from typing import Any


Number = int | float

# Fewer available metrics than this and a stock gets no score.
MIN_SCORE_INPUTS = 3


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


def _percent_to_fraction(value: float | None) -> float | None:
    """Convert a percentage (25 means 25%) to a fraction (0.25).

    Finnhub reports margins, growth and yields in the ``metric`` object as
    percentages. The conversion is unconditional: guessing from the size of the
    value would turn a 0.5% margin into 50%.
    """
    return None if value is None else value / 100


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
            "psAnnual",
        ),
        "priceToBook": _metric(
            metrics,
            "pbAnnual",
            "pbQuarterly",
        ),
        "dividendYield": _percent_to_fraction(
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
        "grossMargin": _percent_to_fraction(
            _metric(metrics, "grossMarginTTM", "grossMarginAnnual")
        ),
        "netMargin": _percent_to_fraction(
            _metric(
                metrics,
                "netProfitMarginTTM",
                "netProfitMarginAnnual",
            )
        ),
        "operatingMargin": _percent_to_fraction(
            _metric(
                metrics,
                "operatingMarginTTM",
                "operatingMarginAnnual",
            )
        ),
        "returnOnAssets": _percent_to_fraction(
            _metric(metrics, "roaTTM", "roaAnnual")
        ),
        "returnOnEquity": _percent_to_fraction(
            _metric(metrics, "roeTTM", "roeAnnual")
        ),
    }


def calculate_growth_metrics(
    metrics_response: Mapping[str, Any] | None,
) -> dict[str, float | None]:
    """Extract current year-over-year growth ratios from Finnhub metrics.

    Multi-year averages (``revenueGrowth5Y``) are deliberately not used as a
    fallback: they are a different measure and would be mislabelled as YoY.
    """
    metrics = get_metric_section(metrics_response)

    return {
        "revenueGrowth": _percent_to_fraction(
            _metric(metrics, "revenueGrowthTTMYoy")
        ),
        "epsGrowth": _percent_to_fraction(
            _metric(metrics, "epsGrowthTTMYoy")
        ),
    }


def calculate_risk_metrics(
    metrics_response: Mapping[str, Any] | None,
) -> dict[str, float | None]:
    """Extract current risk-related ratios from Finnhub metrics."""
    metrics = get_metric_section(metrics_response)

    return {
        "beta": _metric(metrics, "beta"),
        "debtToEquity": _metric(
            metrics,
            # Finnhub's keys contain a slash. Confirm with check_apis.py.
            "totalDebt/totalEquityAnnual",
            "totalDebt/totalEquityQuarterly",
            "totalDebtToEquityAnnual",
            "totalDebtToEquityQuarterly",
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
    limit: int | None = 3,
) -> list[dict[str, Any]]:
    """Convert Marketaux articles to the frontend's ``NewsItem`` shape.

    ``limit=None`` keeps every article.
    """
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

        if limit is not None and len(normalized) >= limit:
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
) -> int | None:
    """Create a transparent 0–100 score from available current metrics.

    Missing metrics contribute neither points nor penalties, but with fewer
    than ``MIN_SCORE_INPUTS`` metrics available there is no score (``None``)
    rather than a neutral 50 that would look like a real rating. This is a
    simple educational score, not investment advice.
    """
    score = 50.0

    pe = _number(valuation.get("peRatio"))
    ps = _number(valuation.get("priceToSales"))
    net_margin = _number(profitability.get("netMargin"))
    revenue_growth = _number(growth.get("revenueGrowth"))
    beta = _number(risk.get("beta"))
    debt_to_equity = _number(risk.get("debtToEquity"))

    available = sum(
        value is not None
        for value in (pe, ps, net_margin, revenue_growth, beta, debt_to_equity)
    )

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

    if ps is not None:
        score += 5 if ps <= 3 else 2 if ps <= 7 else -3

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

    if revenue_growth is not None:
        score += (
            10
            if revenue_growth >= 0.10
            else 5
            if revenue_growth >= 0
            else -5
        )

    if beta is not None:
        score += 3 if beta <= 1.2 else -3 if beta >= 2 else 0

    if debt_to_equity is not None:
        score += (
            3
            if debt_to_equity <= 1
            else -3
            if debt_to_equity >= 2
            else 0
        )

    if available < MIN_SCORE_INPUTS:
        return None

    return max(0, min(100, round(score)))


def recommendation_for_score(score: int | None) -> str | None:
    """Map a score to the frontend's recommendation values.

    There is no recommendation when there was not enough data for a score.
    """
    if score is None:
        return None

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
) -> dict[str, Any] | None:
    """Build the JSON shape expected by the React ``Stock`` type.

    Returns ``None`` when Finnhub has nothing for the ticker. Finnhub answers
    unknown symbols with HTTP 200 and empty or all-zero data, so the caller
    should treat ``None`` as "not found" (404), not as a stock.

    Values that are unavailable are ``None`` (JSON ``null``): price,
    changePercent, every metric, and score/recommendation.
    """
    quote = normalize_quote(quote_response)

    # Finnhub reports a price of 0 for symbols it does not know.
    if quote["price"] is not None and quote["price"] <= 0:
        quote["price"] = None

    valuation = calculate_valuation_metrics(metrics_response)
    profitability = calculate_profitability_metrics(metrics_response)
    growth = calculate_growth_metrics(metrics_response)
    risk = calculate_risk_metrics(metrics_response)

    has_metrics = any(
        value is not None
        for group in (valuation, profitability, growth, risk)
        for value in group.values()
    )
    has_name = bool((profile_response or {}).get("name"))

    if quote["price"] is None and not has_metrics and not has_name:
        return None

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


def build_price_history(
    ticker: str,
    history_response: Mapping[str, Any] | None,
) -> dict[str, Any] | None:
    """Convert Twelve Data daily bars to the React ``PriceHistory`` shape.

    Points are oldest first, one per trading day, with the closing price.
    Returns ``None`` when there are no usable points.
    """
    values = (
        history_response.get("values")
        if isinstance(history_response, Mapping)
        else None
    )

    if not isinstance(values, list):
        return None

    points: dict[str, float] = {}

    for bar in values:
        if not isinstance(bar, Mapping):
            continue

        day = str(bar.get("datetime", ""))[:10]
        close = _number(bar.get("close"))

        try:
            date.fromisoformat(day)
        except ValueError:
            continue

        if close is not None and close > 0:
            points[day] = close

    if not points:
        return None

    return {
        "ticker": ticker.upper(),
        "points": [
            {"date": day, "close": round(points[day], 4)} for day in sorted(points)
        ],
    }


NewsResponses = Mapping[str, Any] | Iterable[Mapping[str, Any] | None] | None


def _merge_articles(news_responses: NewsResponses) -> list[Any]:
    """Combine one or several Marketaux responses, dropping repeated articles."""
    if news_responses is None or isinstance(news_responses, Mapping):
        responses: Iterable[Any] = [news_responses]
    else:
        responses = news_responses

    articles: list[Any] = []
    seen: set[str] = set()

    for response in responses:
        if not isinstance(response, Mapping):
            continue

        data = response.get("data")

        if not isinstance(data, list):
            continue

        for article in data:
            uuid = article.get("uuid") if isinstance(article, Mapping) else None

            if uuid is not None:
                if uuid in seen:
                    continue
                seen.add(uuid)

            articles.append(article)

    return articles


def build_market_sentiment(news_responses: NewsResponses) -> dict[str, Any]:
    """Build the dashboard's market-sentiment response from Marketaux data.

    Accepts one Marketaux response or several (for example successive pages).
    The free plan returns only 3 articles per request, so the counts cover just
    the articles passed in. Articles that appear twice are counted once.
    """
    return calculate_news_sentiment(
        normalize_news({"data": _merge_articles(news_responses)}, limit=None)
    )


def build_sp500_section(
    news_response: Mapping[str, Any] | None,
) -> dict[str, Any] | None:
    """Build the briefing's S&P 500 section from Marketaux news about the index.

    Returns ``None`` when the news could not be fetched. The sentiment is the
    average over the articles, or ``None`` when none of them has a score.
    """
    if news_response is None:
        return None

    news = normalize_news(news_response)
    scores = [
        item["sentimentScore"]
        for item in news
        if item["sentimentScore"] is not None
    ]

    return {
        "sentiment": _sentiment_label(sum(scores) / len(scores)) if scores else None,
        "news": news,
    }


def build_briefing(
    news_responses: NewsResponses,
    today: date | None = None,
    max_takeaways: int = 10,
    sp500_response: Mapping[str, Any] | None = None,
    known_symbols: Collection[str] | None = None,
) -> dict[str, Any]:
    """Build the React ``Briefing`` from Marketaux articles (newest first).

    There is no free source for a written summary, so the summary is a plain
    template: how many stories are bullish/bearish/neutral plus the top
    headlines. Each takeaway's "why it matters" is the article's own
    description.

    Tickers link to stock pages, so only symbols Finnhub covers are listed.
    known_symbols is Finnhub's US symbol list: a ticker must be in it. This
    drops share classes Finnhub names differently (PSA-PP) and foreign
    listings of US companies (0S6.DE), which a company's country can't. When
    the list is unavailable (None), it falls back to companies tagged "us".
    """
    articles = [
        article
        for article in _merge_articles(news_responses)
        if isinstance(article, Mapping)
    ][:max_takeaways]

    takeaways = []

    for index, article in enumerate(articles):
        description = article.get("description") or article.get("snippet")
        tickers: list[str] = []

        for entity in article.get("entities", []) or []:
            if not isinstance(entity, Mapping) or entity.get("type") != "equity":
                continue

            symbol = str(entity.get("symbol") or "")

            if known_symbols is not None:
                if symbol not in known_symbols:
                    continue
            elif str(entity.get("country", "")).lower() != "us":
                continue

            if symbol and symbol not in tickers:
                tickers.append(symbol)

        takeaways.append(
            {
                "id": str(article.get("uuid") or f"story-{index}"),
                "headline": str(article.get("title") or "Untitled article"),
                "whyItMatters": str(description or "No summary available."),
                "sentiment": _sentiment_label(_article_score(article)),
                "tickers": tickers[:5],
                # Marketaux cuts descriptions short, so link to the full story.
                "url": article.get("url"),
            }
        )

    if takeaways:
        counts = calculate_news_sentiment(takeaways)["counts"]
        headlines = "; ".join(item["headline"] for item in takeaways[:3])
        summary = (
            f"{len(takeaways)} stories today: {counts['bullish']} bullish, "
            f"{counts['bearish']} bearish, {counts['neutral']} neutral. "
            f"Top headlines: {headlines}."
        )
    else:
        summary = "No market stories are available right now."

    return {
        "date": (today or date.today()).isoformat(),
        "summary": summary,
        "takeaways": takeaways,
        "sp500": build_sp500_section(sp500_response),
    }
