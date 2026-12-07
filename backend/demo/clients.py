"""Stand-ins for the Finnhub, Marketaux and Twelve Data clients.

Each function has the same signature as the real client and returns JSON in
the same shape the real API does, built from demo.data (a snapshot of the
market at the close on demo.data.AS_OF). Nothing is sent over the network.
Unknown tickers behave like they do upstream: Finnhub returns empty data and
Twelve Data returns an error.
"""

import math
import random
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from types import SimpleNamespace

from clients.errors import ApiError
from demo.data import AS_OF, COMPANIES, FUNDS, MARKET_ARTICLES, SP500_ARTICLES, STOCK_ARTICLES

# Everything with a price history.
PRICED = {**COMPANIES, **FUNDS}

# Long enough for the 5-year chart.
HISTORY_YEARS = 6

# How fast the simulated moves are pulled back toward the anchor line, per day.
REVERSION = 0.08


@lru_cache(maxsize=32)
def _history(symbol: str, today: date = AS_OF) -> tuple[tuple[str, float], ...]:
    """Repeatable daily closes on weekdays, oldest first, ending on AS_OF.

    The anchor prices (a real close N years ago) and the last two closes are
    real; the daily moves between them are SIMULATED: random, bent so the path
    passes through every anchor.
    """
    company = PRICED[symbol]
    rng = random.Random(f"wallstreet-brief-demo:{symbol}")
    first_day = today - timedelta(days=365 * HISTORY_YEARS)
    days = [
        first_day + timedelta(days=offset)
        for offset in range((today - first_day).days + 1)
        if (first_day + timedelta(days=offset)).weekday() < 5
    ]

    # Random daily moves in log-price that drift back toward zero (about a
    # week's half-life), so the path keeps daily noise but never wanders far
    # from the line between the real anchor prices.
    walk = [0.0]
    for _ in days[1:]:
        walk.append(walk[-1] * (1 - REVERSION) + rng.gauss(0, company["daily_volatility"]))

    # The trading day closest to each anchor date, and the log-price wanted there.
    anchors = []
    for years_ago, price in sorted(company["anchors"].items(), reverse=True):
        target = today - timedelta(days=round(365.25 * years_ago))
        index = min(range(len(days)), key=lambda i: abs((days[i] - target).days))
        anchors.append((index, math.log(price)))
    anchors[0] = (0, anchors[0][1])
    anchors[-1] = (len(days) - 1, anchors[-1][1])
    # The real previous close, so the day's change matches the market.
    anchors.insert(-1, (len(days) - 2, math.log(company["previous_close"])))

    # Shift the walk by a correction that is exact at each anchor and changes
    # linearly in between, keeping the day-to-day noise.
    log_prices = []
    for (start, start_log), (end, end_log) in zip(anchors, anchors[1:]):
        start_fix = start_log - walk[start]
        end_fix = end_log - walk[end]
        for i in range(start, end + (1 if end == len(days) - 1 else 0)):
            fraction = (i - start) / (end - start)
            log_prices.append(walk[i] + start_fix + (end_fix - start_fix) * fraction)

    # Over the past year, bend the path with a smooth curve so its lowest and
    # highest closes are the real 52-week low and high. The curve is zero at
    # the real prices that bound the year, and smooth in between, so the daily
    # moves stay as simulated.
    (year_start, _), (year_end, _) = anchors[-3], anchors[-2]
    log_prices[year_start : year_end + 1] = _fit_range(
        log_prices[year_start : year_end + 1],
        *(math.log(price) for price in company["range_52w"]),
    )

    closes = [(day.isoformat(), round(math.exp(log_price), 2)) for day, log_price in zip(days, log_prices)]
    return tuple(closes)


def _smooth_offsets(knots: dict[int, float], length: int) -> list[float]:
    """A curve through knots {index: value}, eased between neighbors."""
    points = sorted(knots.items())
    offsets = []
    for i in range(length):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            if x0 <= i <= x1:
                ease = (1 - math.cos(math.pi * (i - x0) / (x1 - x0))) / 2
                offsets.append(y0 + (y1 - y0) * ease)
                break
    return offsets


def _fit_range(path: list[float], low: float, high: float) -> list[float]:
    """Bend path (log prices) so its minimum is low and its maximum is high.

    The first and last values stay put. The curve's knots sit where the path
    is already highest and lowest, so the new extremes fall on those days, but
    not within a month and a half of either end, where they would mean
    implausible jumps from or to the real prices there.
    """
    knots = {0: 0.0, len(path) - 1: 0.0}
    margin = min(30, len(path) // 4)
    middle = range(margin, len(path) - margin)
    every = range(1, len(path) - 1)
    for _ in range(100):
        offsets = _smooth_offsets(knots, len(path))
        fitted = [value + offset for value, offset in zip(path, offsets)]
        # A day past a bound is pulled back to it, wherever it is; otherwise
        # the highest (lowest) day away from the ends is moved onto it.
        top = max(every, key=fitted.__getitem__)
        if fitted[top] <= high + 1e-9:
            top = max(middle, key=fitted.__getitem__)
        bottom = min(every, key=fitted.__getitem__)
        if fitted[bottom] >= low - 1e-9:
            bottom = min(middle, key=fitted.__getitem__)
        if abs(fitted[top] - high) < 1e-6 and abs(fitted[bottom] - low) < 1e-6:
            break
        knots[top] = offsets[top] + high - fitted[top]
        knots[bottom] = offsets[bottom] + low - fitted[bottom]
    return fitted


# --- Finnhub -----------------------------------------------------------------


async def get_quote(ticker: str) -> dict:
    if ticker not in COMPANIES:
        return {"c": 0, "d": None, "dp": None, "h": 0, "l": 0, "o": 0, "pc": 0, "t": 0}

    (_, previous), (_, close) = _history(ticker)[-2:]
    change = close - previous
    return {
        "c": close,
        "d": round(change, 2),
        "dp": round(change / previous * 100, 4),
        "h": round(max(close, previous) * 1.006, 2),
        "l": round(min(close, previous) * 0.994, 2),
        "o": previous,
        "pc": previous,
        "t": int(datetime.combine(AS_OF, time(21), tzinfo=timezone.utc).timestamp()),  # 4 p.m. ET
    }


async def get_profile(ticker: str) -> dict:
    company = COMPANIES.get(ticker)
    if company is None:
        return {}
    return {
        "ticker": ticker,
        "name": company["name"],
        "country": "US",
        "currency": "USD",
        "finnhubIndustry": company["industry"],
    }


async def get_metrics(ticker: str) -> dict:
    company = COMPANIES.get(ticker)
    return {
        "metric": dict(company["metrics"]) if company else {},
        "series": {},
        "symbol": ticker,
    }


async def get_us_symbols() -> list[dict]:
    return [{"symbol": symbol, "type": "Common Stock"} for symbol in COMPANIES]


# --- Marketaux ---------------------------------------------------------------


def _articles(source, prefix: str) -> list[dict]:
    """The demo articles in Marketaux's shape."""
    return [
        {
            "uuid": f"demo-{prefix}-{index}",
            "title": article["title"],
            "description": article["description"],
            "snippet": article["description"],
            "url": article["url"],
            "source": article["source"],
            "language": "en",
            "published_at": article["published"].replace("Z", ".000000Z"),
            "entities": [
                {
                    "symbol": symbol,
                    "name": COMPANIES.get(symbol, {}).get("name", symbol),
                    "type": kind,
                    "country": "us",
                    "sentiment_score": sentiment,
                    "match_score": match,
                }
                for symbol, kind, sentiment, match in article["entities"]
            ],
        }
        for index, article in enumerate(source)
    ]


async def get_news(
    symbols: list[str] | None = None,
    limit: int = 3,
    page: int = 1,
    min_match_score: float | None = None,
    require_entities: bool = False,
    published_after: datetime | None = None,
) -> dict:
    # The snapshot's stories are from its own few days, so published_after is
    # not applied; otherwise a weekend demo would have no news.
    if symbols:
        wanted = set(symbols)
        pool = (
            _articles(MARKET_ARTICLES, "market")
            + _articles(STOCK_ARTICLES, "stock")
            + _articles(SP500_ARTICLES, "sp500")
        )
        pool.sort(key=lambda article: article["published_at"], reverse=True)
        found = []

        for article in pool:
            entities = [
                entity
                for entity in article["entities"]
                if entity["symbol"] in wanted
                and (min_match_score is None or entity["match_score"] >= min_match_score)
            ]
            if entities:
                # Like filter_entities=true: list only the requested companies.
                found.append({**article, "entities": entities})
    else:
        found = _articles(MARKET_ARTICLES, "market")

    start = (page - 1) * limit
    data = found[start : start + limit]
    return {
        "meta": {"found": len(found), "returned": len(data), "limit": limit, "page": page},
        "data": data,
    }


# --- Twelve Data -------------------------------------------------------------


async def get_daily_history(symbol: str, start: date) -> dict:
    if symbol not in PRICED:
        raise ApiError("Twelve Data request failed: code 404", 404)

    return {
        "meta": {"symbol": symbol, "interval": "1day", "currency": "USD"},
        "values": [
            {"datetime": day, "close": f"{close:.5f}"}
            for day, close in _history(symbol)
            if day >= start.isoformat()
        ],
        "status": "ok",
    }


finnhub = SimpleNamespace(
    get_quote=get_quote,
    get_profile=get_profile,
    get_metrics=get_metrics,
    get_us_symbols=get_us_symbols,
)
marketaux = SimpleNamespace(get_news=get_news)
twelvedata = SimpleNamespace(get_daily_history=get_daily_history)
