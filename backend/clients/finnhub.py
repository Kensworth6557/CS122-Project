"""Finnhub: price, company profile and metrics.

Functions return Finnhub's JSON as received.
Docs: https://finnhub.io/docs/api
"""

from clients.request import get_json
from config import get_key

BASE_URL = "https://finnhub.io/api/v1"


async def _get(path: str, params: dict) -> dict:
    return await get_json(
        "Finnhub",
        f"{BASE_URL}{path}",
        params=params,
        headers={"X-Finnhub-Token": get_key("FINNHUB_API_KEY")},
    )


async def get_quote(ticker: str) -> dict:
    """Current price data."""
    return await _get("/quote", {"symbol": ticker})


async def get_profile(ticker: str) -> dict:
    """Company name and other basic information."""
    return await _get("/stock/profile2", {"symbol": ticker})


async def get_us_symbols() -> list[dict]:
    """Every symbol Finnhub covers on US exchanges (tens of thousands).

    Finnhub answers with a redirect to a signed file on static2.finnhub.io,
    which is followed without the API key header. The file is large, so this
    should be cached rather than called per request.
    """
    return await get_json(
        "Finnhub",
        f"{BASE_URL}/stock/symbol",
        params={"exchange": "US"},
        headers={"X-Finnhub-Token": get_key("FINNHUB_API_KEY")},
        redirect_hosts=("finnhub.io",),
        timeout=60.0,
    )


async def get_metrics(ticker: str) -> dict:
    """Fundamental metrics such as valuation, margins, growth and risk."""
    return await _get("/stock/metric", {"symbol": ticker, "metric": "all"})
