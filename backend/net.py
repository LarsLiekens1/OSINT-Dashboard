# Shared HTTP helpers: one place for User-Agent, timeouts and clean error messages.
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException

import config


def client(**kwargs) -> httpx.AsyncClient:
    # Async client with a clear User-Agent and timeout
    return httpx.AsyncClient(
        headers={"User-Agent": config.USER_AGENT},
        timeout=kwargs.pop("timeout", config.HTTP_TIMEOUT),
        follow_redirects=True,
        **kwargs,
    )


async def get(url: str, *, timeout: float | None = None, **kwargs) -> httpx.Response:
    # GET request; turns network problems into clear API errors for the UI
    host = urlparse(url).netloc
    try:
        async with client(timeout=timeout or config.HTTP_TIMEOUT) as c:
            r = await c.get(url, **kwargs)
    except httpx.TimeoutException:
        raise HTTPException(504, f"Timeout: {host} did not respond in time.")
    except httpx.RequestError:
        raise HTTPException(502, f"Could not connect to {host}.")
    if r.status_code == 429:
        raise HTTPException(429, f"Rate limit reached at {host}. Wait a moment and try again.")
    return r


async def get_json(url: str, **kwargs):
    # Like get(), but expects a valid JSON response
    r = await get(url, **kwargs)
    if r.status_code >= 400:
        raise HTTPException(502, f"{urlparse(url).netloc} returned an error (HTTP {r.status_code}).")
    try:
        return r.json()
    except ValueError:
        raise HTTPException(502, f"Invalid response from {urlparse(url).netloc}.")
