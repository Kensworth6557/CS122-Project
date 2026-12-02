"""Marketaux: financial news with per-company sentiment scores.

The free plan allows 100 requests a day and 3 articles per request.
Docs: https://www.marketaux.com/documentation
"""

from clients.request import get_json
from config import get_key

NEWS_URL = "https://api.marketaux.com/v1/news/all"


async def get_news(
    symbols: list[str] | None = None,
    limit: int = 3,
    page: int = 1,
) -> dict:
    """Latest English news, optionally only about the given tickers.

    Returns Marketaux's JSON as received. Sentiment is in
    data[].entities[].sentiment_score, from -1 to 1. Each page is one request
    against the daily quota.
    """
    params = {
        "api_token": get_key("MARKETAUX_API_KEY"),
        "language": "en",
        "limit": limit,
    }
    if page > 1:
        params["page"] = page
    if symbols:
        params["symbols"] = ",".join(symbols)
        # Only list the requested companies in each article's entities.
        params["filter_entities"] = "true"

    return await get_json("Marketaux", NEWS_URL, params=params)
