"""Marketaux: financial news with per-company sentiment scores.

The free plan allows 100 requests a day and 3 articles per request.
Docs: https://www.marketaux.com/documentation
"""

from datetime import datetime, timezone

from clients.request import get_json
from config import get_key

NEWS_URL = "https://api.marketaux.com/v1/news/all"

# For per-stock news. Checked on AAPL: below about 12 the top results were
# articles that only mention Apple in passing; at 20 they were about Apple.
# Small companies may get few or no results at this level.
STOCK_NEWS_MIN_MATCH_SCORE = 20


async def get_news(
    symbols: list[str] | None = None,
    limit: int = 3,
    page: int = 1,
    min_match_score: float | None = None,
    require_entities: bool = False,
    published_after: datetime | None = None,
) -> dict:
    """Latest English news, optionally only about the given tickers.

    Returns Marketaux's JSON as received. Sentiment is in
    data[].entities[].sentiment_score, from -1 to 1. Each page is one request
    against the daily quota.

    min_match_score drops articles that only mention a company in passing: an
    entity's match_score is how strongly the article is about it, and its
    sentiment_score only describes that mention. Unset keeps everything.

    published_after drops older articles. It must be timezone-aware.
    """
    params = {
        "api_token": get_key("MARKETAUX_API_KEY"),
        "language": "en",
        "limit": limit,
    }
    if page > 1:
        params["page"] = page
    if min_match_score is not None:
        params["min_match_score"] = min_match_score
    if require_entities:
        # Skip articles with no tagged company, since they have no sentiment.
        params["must_have_entities"] = "true"
    if published_after is not None:
        # Marketaux reads this as UTC and does not accept an offset.
        params["published_after"] = published_after.astimezone(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%S"
        )
    if symbols:
        params["symbols"] = ",".join(symbols)
        # Only list the requested companies in each article's entities.
        params["filter_entities"] = "true"

    return await get_json("Marketaux", NEWS_URL, params=params)
