# Gedeelde HTTP-helpers: één plek voor User-Agent, timeouts en nette foutmeldingen.
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException

import config


def client(**kwargs) -> httpx.AsyncClient:
    # Async client met duidelijke User-Agent en timeout
    return httpx.AsyncClient(
        headers={"User-Agent": config.USER_AGENT},
        timeout=kwargs.pop("timeout", config.HTTP_TIMEOUT),
        follow_redirects=True,
        **kwargs,
    )


async def get(url: str, *, timeout: float | None = None, **kwargs) -> httpx.Response:
    # GET-request; vertaalt netwerkproblemen naar duidelijke API-fouten voor de UI
    host = urlparse(url).netloc
    try:
        async with client(timeout=timeout or config.HTTP_TIMEOUT) as c:
            r = await c.get(url, **kwargs)
    except httpx.TimeoutException:
        raise HTTPException(504, f"Timeout: {host} reageerde niet op tijd.")
    except httpx.RequestError:
        raise HTTPException(502, f"Kon geen verbinding maken met {host}.")
    if r.status_code == 429:
        raise HTTPException(429, f"Rate limit bereikt bij {host}. Wacht even en probeer opnieuw.")
    return r


async def get_json(url: str, **kwargs):
    # Zoals get(), maar verwacht een geldige JSON-response
    r = await get(url, **kwargs)
    if r.status_code >= 400:
        raise HTTPException(502, f"{urlparse(url).netloc} gaf een fout (HTTP {r.status_code}).")
    try:
        return r.json()
    except ValueError:
        raise HTTPException(502, f"Ongeldig antwoord van {urlparse(url).netloc}.")
