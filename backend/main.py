import asyncio
import logging
import re

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from cache import cached
from clients import finnhub, marketaux
from clients.errors import ApiError
from config import ConfigError
from data_analysis import build_briefing, build_market_sentiment, build_stock_response

logger = logging.getLogger("wallstreet_brief")

app = FastAPI()

MINUTE = 60
HOUR = 60 * MINUTE
DAY = 24 * HOUR

# Cache lifetimes. Marketaux allows 100 requests a day, so market news is
# fetched in 3 pages every 3 hours (at most 24 requests a day).
QUOTE_TTL = MINUTE
FUNDAMENTALS_TTL = DAY
STOCK_NEWS_TTL = HOUR
MARKET_NEWS_TTL = 3 * HOUR
MARKET_NEWS_PAGES = 3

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


async def _market_news() -> list[dict]:
    async def fetch():
        return await asyncio.gather(
            *(
                marketaux.get_news(page=page, require_entities=True)
                for page in range(1, MARKET_NEWS_PAGES + 1)
            )
        )

    return await cached("news:market", MARKET_NEWS_TTL, fetch)


async def _stock_news(symbol: str) -> dict | None:
    """News is a bonus on the stock page, so a news failure does not fail it."""
    try:
        return await cached(
            f"news:{symbol}",
            STOCK_NEWS_TTL,
            lambda: marketaux.get_news(
                [symbol],
                min_match_score=marketaux.STOCK_NEWS_MIN_MATCH_SCORE,
            ),
        )
    except ApiError as error:
        logger.warning("News for %s unavailable: %s", symbol, error)
        return None


@app.get("/api/briefing")
async def briefing():
    return build_briefing(await _market_news())


@app.get("/api/market-sentiment")
async def market_sentiment():
    return build_market_sentiment(await _market_news())


@app.get("/api/stocks/{ticker}")
async def stock(ticker: str, news: bool = True):
    """A stock's price, metrics, score and related news. 404 if unknown.

    news=false skips the news lookup (used by list views that don't show it).
    """
    if not TICKER_PATTERN.match(ticker):
        raise HTTPException(status_code=404, detail="Unknown ticker")

    symbol = ticker.upper()

    quote, profile, metrics = await asyncio.gather(
        cached(f"quote:{symbol}", QUOTE_TTL, lambda: finnhub.get_quote(symbol)),
        cached(
            f"profile:{symbol}",
            FUNDAMENTALS_TTL,
            lambda: finnhub.get_profile(symbol),
        ),
        cached(
            f"metrics:{symbol}",
            FUNDAMENTALS_TTL,
            lambda: finnhub.get_metrics(symbol),
        ),
    )

    result = build_stock_response(symbol, quote, profile, metrics)

    if result is None:
        raise HTTPException(status_code=404, detail="Unknown ticker")

    if news:
        # Only after the stock is known to exist, so a mistyped ticker doesn't
        # spend one of the day's Marketaux requests.
        result = build_stock_response(
            symbol, quote, profile, metrics, await _stock_news(symbol)
        )

    return result
