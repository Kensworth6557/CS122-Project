import asyncio
import logging
import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from cache import cached
from clients import finnhub, marketaux, twelvedata
from clients.errors import ApiError
from config import ConfigError
from demo import clients as demo_clients
from data_analysis import (
    build_briefing,
    build_market_sentiment,
    build_price_history,
    build_stock_response,
)

logger = logging.getLogger("wallstreet_brief")

app = FastAPI()

MINUTE = 60
HOUR = 60 * MINUTE
DAY = 24 * HOUR

# Cache lifetimes. Marketaux allows 100 requests a day, so market news is
# fetched in 3 pages and S&P 500 news in 1 request, every 3 hours, starting
# over at midnight (at most 36 requests a day).
QUOTE_TTL = MINUTE
FUNDAMENTALS_TTL = DAY
STOCK_NEWS_TTL = HOUR
MARKET_NEWS_TTL = 3 * HOUR
MARKET_NEWS_PAGES = 3
# Daily closes change once a day; Twelve Data allows 800 requests a day.
HISTORY_TTL = 6 * HOUR
# The longest chart range is 5 years; the extra week gives a starting point
# on or before the range start even across weekends and holidays.
HISTORY_DAYS = 5 * 366 + 7
# The index itself and the largest ETF tracking it, since news is tagged with both.
SP500_SYMBOLS = ["^GSPC", "SPY"]

TICKER_PATTERN = re.compile(r"^[A-Za-z0-9.\-]{1,10}$")


@app.get("/")
async def root():
    return {"message": "Hello, World!"}


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, error: ApiError):
    # Rate limited upstream means "try again later"; anything else is a bad
    # gateway. The message never contains an API key.
    status = 503 if error.status_code == 429 else 502
    return JSONResponse({"detail": str(error)}, status_code=status)


@app.exception_handler(ConfigError)
async def config_error_handler(request: Request, error: ConfigError):
    return JSONResponse({"detail": str(error)}, status_code=500)


@dataclass(frozen=True)
class Sources:
    """Where data comes from: the real APIs, or the offline demo stand-ins."""

    finnhub: Any
    marketaux: Any
    twelvedata: Any
    # Keeps demo and live results apart in the shared cache.
    cache_prefix: str


LIVE = Sources(finnhub, marketaux, twelvedata, cache_prefix="")
DEMO = Sources(
    demo_clients.finnhub,
    demo_clients.marketaux,
    demo_clients.twelvedata,
    cache_prefix="demo:",
)


def get_sources(x_demo_mode: Annotated[str | None, Header()] = None) -> Sources:
    """Demo data when the request has the header X-Demo-Mode: 1 (the UI's
    demo switch sends it). Demo mode makes no API calls at all."""
    return DEMO if x_demo_mode == "1" else LIVE


SourcesDep = Annotated[Sources, Depends(get_sources)]


def _midnight(day: date) -> datetime:
    """The start of day, in the server's timezone."""
    return datetime.combine(day, time.min).astimezone()


async def _market_news(src: Sources, today: date) -> list[dict]:
    """Market news published since midnight of today."""

    async def fetch():
        return await asyncio.gather(
            *(
                src.marketaux.get_news(
                    page=page,
                    require_entities=True,
                    published_after=_midnight(today),
                )
                for page in range(1, MARKET_NEWS_PAGES + 1)
            )
        )

    # The date is part of the key so yesterday's news isn't served after midnight.
    return await cached(f"{src.cache_prefix}news:market:{today.isoformat()}", MARKET_NEWS_TTL, fetch)


async def _us_symbols(src: Sources) -> frozenset[str] | None:
    """Symbols Finnhub covers on US exchanges, refreshed daily.

    Only the names are kept: the full list is about 8 MB. On failure the
    briefing falls back to its country check rather than failing.
    """

    async def fetch():
        listing = await src.finnhub.get_us_symbols()
        # An empty or malformed list would hide every ticker, so treat it as a
        # failure and use the fallback instead.
        if not isinstance(listing, list) or not listing:
            raise ApiError("Finnhub returned an empty US symbol list")
        return frozenset(
            str(item["symbol"])
            for item in listing
            if isinstance(item, dict) and item.get("symbol")
        )

    try:
        return await cached(f"{src.cache_prefix}symbols:us", DAY, fetch)
    except ApiError as error:
        logger.warning("US symbol list unavailable: %s", error)
        return None


async def _sp500_news(src: Sources, today: date) -> dict | None:
    """Today's S&P 500 news. A failure here does not fail the whole briefing."""
    try:
        return await cached(
            f"{src.cache_prefix}news:sp500:{today.isoformat()}",
            MARKET_NEWS_TTL,
            lambda: src.marketaux.get_news(SP500_SYMBOLS, published_after=_midnight(today)),
        )
    except ApiError as error:
        logger.warning("S&P 500 news unavailable: %s", error)
        return None


async def _stock_news(src: Sources, symbol: str) -> dict | None:
    """News is a bonus on the stock page, so a news failure does not fail it."""
    try:
        return await cached(
            f"{src.cache_prefix}news:{symbol}",
            STOCK_NEWS_TTL,
            lambda: src.marketaux.get_news(
                [symbol],
                min_match_score=marketaux.STOCK_NEWS_MIN_MATCH_SCORE,
            ),
        )
    except ApiError as error:
        logger.warning("News for %s unavailable: %s", symbol, error)
        return None


@app.get("/api/briefing")
async def briefing(src: SourcesDep):
    # Read the date once, so the news and the date shown can't disagree.
    today = date.today()
    market, sp500, symbols = await asyncio.gather(
        _market_news(src, today), _sp500_news(src, today), _us_symbols(src)
    )
    return build_briefing(
        market, today=today, sp500_response=sp500, known_symbols=symbols
    )


@app.get("/api/market-sentiment")
async def market_sentiment(src: SourcesDep):
    return build_market_sentiment(await _market_news(src, date.today()))


@app.get("/api/stocks/{ticker}")
async def stock(ticker: str, src: SourcesDep, news: bool = True):
    """A stock's price, metrics, score and related news. 404 if unknown.

    news=false skips the news lookup (used by list views that don't show it).
    """
    if not TICKER_PATTERN.match(ticker):
        raise HTTPException(status_code=404, detail="Unknown ticker")

    symbol = ticker.upper()

    quote, profile, metrics = await asyncio.gather(
        cached(f"{src.cache_prefix}quote:{symbol}", QUOTE_TTL, lambda: src.finnhub.get_quote(symbol)),
        cached(
            f"{src.cache_prefix}profile:{symbol}",
            FUNDAMENTALS_TTL,
            lambda: src.finnhub.get_profile(symbol),
        ),
        cached(
            f"{src.cache_prefix}metrics:{symbol}",
            FUNDAMENTALS_TTL,
            lambda: src.finnhub.get_metrics(symbol),
        ),
    )

    result = build_stock_response(symbol, quote, profile, metrics)

    if result is None:
        raise HTTPException(status_code=404, detail="Unknown ticker")

    if news:
        # Only after the stock is known to exist, so a mistyped ticker doesn't
        # spend one of the day's Marketaux requests.
        result = build_stock_response(
            symbol, quote, profile, metrics, await _stock_news(src, symbol)
        )

    return result


@app.get("/api/stocks/{ticker}/history")
async def stock_history(ticker: str, src: SourcesDep):
    """About 5 years of daily closing prices, oldest first. 404 if unknown.

    The UI cuts this into its chart ranges (1M, 6M, YTD, 1Y, 5Y), so switching
    ranges costs no extra requests.
    """
    if not TICKER_PATTERN.match(ticker):
        raise HTTPException(status_code=404, detail="Unknown ticker")

    symbol = ticker.upper()
    start = date.today() - timedelta(days=HISTORY_DAYS)

    try:
        response = await cached(
            f"{src.cache_prefix}history:{symbol}",
            HISTORY_TTL,
            lambda: src.twelvedata.get_daily_history(symbol, start),
        )
    except ApiError as error:
        # Twelve Data answers an unknown symbol with 400 or 404.
        if error.status_code in (400, 404):
            raise HTTPException(status_code=404, detail="No price history") from None
        raise

    result = build_price_history(symbol, response)

    if result is None:
        raise HTTPException(status_code=404, detail="No price history")

    return result
