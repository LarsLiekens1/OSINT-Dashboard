# Account check: on which services is an email address registered? (like the tool "holehe")
#
# IMPORTANT, and a good point for any OSINT talk: this only uses SILENT checks.
# Many tools abuse "forgot password" forms to test this, but that sends a reset email to the
# owner (they notice) and misuses the site. Here we only use endpoints that answer quietly:
# - Spotify / Adobe / WordPress: the sign-up or login step says "this email is already in use"
# - Gravatar: a public profile linked to the hash of the email
import asyncio
import hashlib

import httpx
from fastapi import APIRouter, Query

import history
import net
from tools.breach import valid_email

router = APIRouter()


def result(service: str, status: str, detail: str, url: str | None = None, **extra) -> dict:
    # status: "registered", "not_registered", "error" or "unknown"
    return {"service": service, "status": status, "detail": detail, "url": url, **extra}


async def spotify(c: httpx.AsyncClient, email: str) -> dict:
    # Sign-up form validation: status 20 = "That email is already registered", 1 = available
    r = await c.get("https://spclient.wg.spotify.com/signup/public/v1/account", params={"validate": "1", "email": email})
    code = r.json().get("status") if r.status_code == 200 else None
    if code == 20:
        return result("Spotify", "registered", "email already registered (sign-up check)", "https://open.spotify.com")
    if code == 1:
        return result("Spotify", "not_registered", "email available for sign-up")
    return result("Spotify", "unknown", f"unexpected answer (status {code or r.status_code})")


async def wordpress(c: httpx.AsyncClient, email: str) -> dict:
    # Login options endpoint: an existing account answers "log in with your username instead"
    r = await c.get(f"https://public-api.wordpress.com/rest/v1.1/users/{email}/auth-options")
    error = r.json().get("error") if r.headers.get("content-type", "").startswith("application/json") else None
    if r.status_code == 403 and error == "email_login_not_allowed":
        return result("WordPress.com", "registered", "account exists (login options check)", "https://wordpress.com")
    if r.status_code == 404 and error == "unknown_user":
        return result("WordPress.com", "not_registered", "user does not exist")
    if r.status_code == 200:
        return result("WordPress.com", "registered", "account exists", "https://wordpress.com")
    return result("WordPress.com", "unknown", f"unexpected answer (HTTP {r.status_code})")


async def adobe(c: httpx.AsyncClient, email: str) -> dict:
    # First step of the Adobe login: returns the login methods of an existing account, or []
    r = await c.post("https://auth.services.adobe.com/signin/v2/users/accounts", json={"username": email},
                     headers={"X-IMS-ClientId": "adobedotcom2", "Content-Type": "application/json"})
    if r.status_code != 200:
        return result("Adobe", "unknown", f"unexpected answer (HTTP {r.status_code})")
    accounts = r.json()
    if not accounts:
        return result("Adobe", "not_registered", "no account")
    methods = [m["id"] for a in accounts for m in a.get("authenticationMethods", [])]
    return result("Adobe", "registered", f"account exists (login methods: {', '.join(methods) or '?'})", "https://account.adobe.com")


async def gravatar(c: httpx.AsyncClient, email: str) -> dict:
    # Public profile linked to the SHA-256 hash of the email: name, job, location, other accounts
    h = hashlib.sha256(email.lower().encode()).hexdigest()
    r = await c.get(f"https://api.gravatar.com/v3/profiles/{h}")
    if r.status_code == 404:
        return result("Gravatar", "not_registered", "no public profile")
    if r.status_code != 200:
        return result("Gravatar", "unknown", f"unexpected answer (HTTP {r.status_code})")
    d = r.json()
    profile = {
        "name": d.get("display_name"), "location": d.get("location"), "job title": d.get("job_title"),
        "company": d.get("company"), "pronouns": d.get("pronouns"), "about": (d.get("description") or "")[:300],
        "avatar": d.get("avatar_url"),
        "linked accounts": [{"service": a.get("service_label"), "url": a.get("url")}
                            for a in d.get("verified_accounts", []) if not a.get("is_hidden")],
    }
    return result("Gravatar", "registered", "public profile found", d.get("profile_url"), profile=profile)


CHECKS = [gravatar, spotify, wordpress, adobe]


async def run(check, c, email) -> dict:
    # One broken service must never break the others
    try:
        return await check(c, email)
    except httpx.TimeoutException:
        return result(check.__name__.capitalize(), "error", "timeout")
    except (httpx.HTTPError, ValueError, KeyError):
        return result(check.__name__.capitalize(), "error", "request failed")


@router.get("/accounts")
async def account_check(email: str = Query(..., max_length=320)):
    email = valid_email(email.strip())
    async with net.client(timeout=12) as c:
        results = await asyncio.gather(*(run(check, c, email) for check in CHECKS))
    registered = [r["service"] for r in results if r["status"] == "registered"]
    history.add("accounts", email, f"registered on: {', '.join(registered)}" if registered else "no accounts found")
    return {"email": email, "registered": len(registered), "checked": len(results), "results": results}
