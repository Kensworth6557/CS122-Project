"""Twelve Data: daily price history for the stock chart.

The free (Basic) plan allows 8 requests a minute and 800 a day; one
time_series request costs 1 credit and returns up to 5000 daily bars.
Docs: https://twelvedata.com/docs/market-data/time-series
"""

from datetime import date

from clients.errors import ApiError
from clients.request import get_json
from config import get_key

TIME_SERIES_URL = "https://api.twelvedata.com/time_series"


async def get_daily_history(symbol: str, start: date) -> dict:
    """Daily bars from start to today, oldest first.

    Returns Twelve Data's JSON as received: values[] holds datetime, open,
    high, low, close and volume, with the numbers as strings.
    """
    response = await get_json(
        "Twelve Data",
        TIME_SERIES_URL,
        params={
            "symbol": symbol,
            "interval": "1day",
            "start_date": start.isoformat(),
            "order": "asc",
            "outputsize": 5000,
        },
        # The documented header form keeps the key out of the URL.
        headers={"Authorization": f"apikey {get_key('TWELVEDATA_API_KEY')}"},
    )

    # Errors can also arrive as a JSON body with status "error" and a code.
    if not isinstance(response, dict) or response.get("status") == "error":
        code = response.get("code") if isinstance(response, dict) else None
        status = code if isinstance(code, int) else None
        raise ApiError(
            f"Twelve Data request failed: code {status or 'unknown'}",
            status,
        )

    return response
