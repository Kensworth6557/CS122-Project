"""Calls each API function once for one ticker and prints the results.

Run from backend/:  python check_apis.py [TICKER]
Uses 3 Finnhub requests and 1 Marketaux request.
"""

import asyncio
import json
import sys

from clients import finnhub, marketaux
from clients.errors import ApiError
from config import ConfigError


async def main(ticker: str) -> int:
    checks = {
        "Finnhub quote": lambda: finnhub.get_quote(ticker),
        "Finnhub profile": lambda: finnhub.get_profile(ticker),
        "Finnhub metrics": lambda: finnhub.get_metrics(ticker),
        "Marketaux news": lambda: marketaux.get_news([ticker]),
    }
    failed = 0

    for name, call in checks.items():
        print(f"\n=== {name} ({ticker}) ===")
        try:
            result = await call()
        except (ApiError, ConfigError) as error:
            print(f"FAILED: {error}")
            failed += 1
            continue

        if name == "Finnhub metrics":
            # The full response is very long, so show only what the UI needs.
            words = ("pe", "ps", "margin", "revenuegrowth", "beta", "debt")
            result = {
                key: value
                for key, value in sorted(result.get("metric", {}).items())
                if any(word in key.lower() for word in words)
            }
        print(json.dumps(result, indent=2))

    return 1 if failed else 0


if __name__ == "__main__":
    symbol = sys.argv[1].upper() if len(sys.argv) > 1 else "AAPL"
    sys.exit(asyncio.run(main(symbol)))
