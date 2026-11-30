"""Shared GET helper. Error messages never include the URL or any key."""

import logging

import httpx

from clients.errors import ApiError

TIMEOUT_SECONDS = 10.0

# httpx logs full request URLs at INFO level, and Marketaux puts the key there.
logging.getLogger("httpx").setLevel(logging.WARNING)


async def get_json(
    service: str,
    url: str,
    *,
    params: dict | None = None,
    headers: dict | None = None,
):
    # "from None" keeps the httpx exception, which can hold the URL, out of
    # tracebacks.
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
            response = await client.get(url, params=params, headers=headers)
    except httpx.HTTPError as error:
        raise ApiError(
            f"{service} request failed: {type(error).__name__}"
        ) from None

    if not response.is_success:
        reason = " (rate limit reached)" if response.status_code == 429 else ""
        raise ApiError(
            f"{service} request failed: HTTP {response.status_code}{reason}",
            response.status_code,
        )

    try:
        return response.json()
    except ValueError:
        raise ApiError(
            f"{service} returned a response that is not JSON",
            response.status_code,
        ) from None
