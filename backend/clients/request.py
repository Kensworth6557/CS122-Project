"""Shared GET helper. Error messages never include the URL or any key."""

import logging
from urllib.parse import urlsplit

import httpx

from clients.errors import ApiError

TIMEOUT_SECONDS = 10.0

# httpx logs full request URLs at INFO level, and Marketaux puts the key there.
logging.getLogger("httpx").setLevel(logging.WARNING)


def _allowed_redirect(location: str, hosts: tuple[str, ...]) -> bool:
    parts = urlsplit(location)
    host = (parts.hostname or "").lower()
    return parts.scheme == "https" and any(
        host == allowed or host.endswith(f".{allowed}") for allowed in hosts
    )


async def get_json(
    service: str,
    url: str,
    *,
    params: dict | None = None,
    headers: dict | None = None,
    redirect_hosts: tuple[str, ...] = (),
    timeout: float = TIMEOUT_SECONDS,
):
    """GET url and return its JSON.

    Redirects are not followed, except one hop to an https URL on a host in
    redirect_hosts (or its subdomains). That second request is sent without
    headers, so API keys in headers never go to the redirect target.
    """
    # "from None" keeps the httpx exception, which can hold the URL, out of
    # tracebacks.
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(url, params=params, headers=headers)

            location = response.headers.get("location", "")
            if (
                response.is_redirect
                and redirect_hosts
                and _allowed_redirect(location, redirect_hosts)
            ):
                response = await client.get(location)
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
