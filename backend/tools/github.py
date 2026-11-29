# GitHub OSINT: everything a public GitHub account reveals.
# - profile (name, company, location, blog...)
# - email addresses from commits (git stores the author's email in every commit!)
# - the REAL timezone of the developer: every git commit stores its local UTC offset (e.g. +0100)
# - an activity pattern (which hours/days someone is active) -> estimated timezone and daily rhythm
# Source: the public GitHub API (60 requests/hour without a token, 5000 with a free GITHUB_TOKEN).
import asyncio
import re
from collections import Counter
from datetime import datetime

import httpx
from fastapi import APIRouter, HTTPException, Query

import config
import history
import net

router = APIRouter()

API = "https://api.github.com"
USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")  # GitHub's own rules
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def api_headers() -> dict:
    h = {"Accept": "application/vnd.github+json"}
    if config.GITHUB_TOKEN:
        h["Authorization"] = f"Bearer {config.GITHUB_TOKEN}"
    return h


async def gh(client: httpx.AsyncClient, path: str, **params):
    # One GitHub API call with clear errors (404 = no such user, 403 + remaining 0 = rate limit)
    try:
        r = await client.get(API + path, params=params, headers=api_headers())
    except httpx.TimeoutException:
        raise HTTPException(504, "Timeout: GitHub did not respond in time.")
    except httpx.RequestError:
        raise HTTPException(502, "Could not connect to GitHub.")
    if r.status_code in (403, 429) and r.headers.get("x-ratelimit-remaining") == "0":
        raise HTTPException(429, "GitHub rate limit reached (60 requests/hour without a token). "
                                 "Add a free GITHUB_TOKEN to .env for 5000/hour.")
    if r.status_code == 404:
        return None
    if r.status_code == 409:  # empty repository
        return []
    if r.status_code >= 400:
        raise HTTPException(502, f"GitHub returned an error (HTTP {r.status_code}).")
    return r.json()


async def patch_header(client: httpx.AsyncClient, owner: str, repo: str, sha: str) -> dict | None:
    # The .patch of a commit starts with "From: Name <email>" and "Date: ... +0100":
    # the original timezone of the author's computer. We only read the first few KB.
    url = f"https://github.com/{owner}/{repo}/commit/{sha}.patch"
    try:
        async with client.stream("GET", url) as r:
            if r.status_code != 200:
                return None
            head = b""
            async for chunk in r.aiter_bytes():
                head += chunk
                if len(head) > 4096:
                    break
    except httpx.HTTPError:
        return None
    text = head.decode("utf-8", "ignore")
    date = re.search(r"^Date: (.+)$", text, re.M)
    if not date:
        return None
    offset = re.search(r"([+-]\d{4})\s*$", date[1])
    return {"date": date[1].strip(), "offset": offset[1] if offset else None}


def estimate_offset(hours: list[int]) -> int | None:
    # Find the 6-hour window with the least activity: that's when the person sleeps.
    # Assume that night is 01:00-07:00 local time -> local time = UTC + offset.
    if len(hours) < 15:
        return None
    counts = [0] * 24
    for h in hours:
        counts[h] += 1
    start = min(range(24), key=lambda h: sum(counts[(h + i) % 24] for i in range(6)))
    offset = (1 - start) % 24
    return offset - 24 if offset > 12 else offset


def fmt_offset(o: str | int) -> str:
    # "+0100" or 1 -> "UTC+01:00"
    if isinstance(o, int):
        return f"UTC{'+' if o >= 0 else '-'}{abs(o):02}:00"
    return f"UTC{o[0]}{o[1:3]}:{o[3:]}"


@router.get("/github")
async def github_lookup(username: str = Query(..., max_length=39)):
    username = username.strip()
    if not USERNAME_RE.fullmatch(username):
        raise HTTPException(400, "Invalid GitHub username (letters, digits and single dashes, max 39).")

    async with net.client(timeout=15) as client:
        user = await gh(client, f"/users/{username}")
        if user is None:
            raise HTTPException(404, f"GitHub user '{username}' does not exist.")
        login = user["login"]
        repos, orgs, events = await asyncio.gather(
            gh(client, f"/users/{login}/repos", per_page=100, sort="pushed"),
            gh(client, f"/users/{login}/orgs"),
            gh(client, f"/users/{login}/events/public", per_page=100),
        )
        repos, orgs, events = repos or [], orgs or [], events or []

        # Commits of the user in their 3 most recently pushed own (non-fork) repos
        own = [r for r in repos if not r.get("fork")][:3]
        commit_lists = await asyncio.gather(*(gh(client, f"/repos/{login}/{r['name']}/commits", author=login, per_page=30) for r in own))
        commits = []
        for repo, items in zip(own, commit_lists):
            for c in items or []:
                commits.append((repo["name"], c))

        # Real timezone from the .patch of the 6 most recent commits
        recent = sorted(commits, key=lambda rc: rc[1]["commit"]["author"]["date"], reverse=True)[:6]
        patches = await asyncio.gather(*(patch_header(client, login, repo, c["sha"]) for repo, c in recent))

    # Email addresses (and names) found in commits
    emails = Counter()
    names = Counter()
    for _, c in commits:
        author = c["commit"]["author"]
        emails[author.get("email", "")] += 1
        names[author.get("name", "")] += 1
    email_list = [
        {"email": e, "commits": n, "private": e.endswith("users.noreply.github.com")}
        for e, n in emails.most_common() if e
    ]

    # Activity: timestamps of public events + commits (all in UTC)
    stamps = [e["created_at"] for e in events] + [c["commit"]["author"]["date"] for _, c in commits]
    times = [datetime.fromisoformat(s.replace("Z", "+00:00")) for s in stamps if s]
    hours = [t.hour for t in times]
    by_hour = [hours.count(h) for h in range(24)]
    by_day = [sum(1 for t in times if t.weekday() == d) for d in range(7)]
    estimate = estimate_offset(hours)
    git_offsets = Counter(p["offset"] for p in patches if p and p.get("offset"))

    own_repos = [r for r in repos if not r.get("fork")]
    languages = Counter(r["language"] for r in own_repos if r.get("language"))
    top_repos = sorted(own_repos, key=lambda r: r.get("stargazers_count", 0), reverse=True)[:10]

    history.add("github", login, f"{len(email_list)} emails, {len(repos)} repos"
                + (f", git timezone {fmt_offset(git_offsets.most_common(1)[0][0])}" if git_offsets else ""))
    return {
        "username": login,
        "avatar": user.get("avatar_url"),
        "url": user.get("html_url"),
        "profile": {
            "name": user.get("name"), "company": user.get("company"), "location": user.get("location"),
            "email (public)": user.get("email"), "blog": user.get("blog") or None, "bio": user.get("bio"),
            "twitter": user.get("twitter_username"), "hireable": user.get("hireable"),
            "followers": user.get("followers"), "following": user.get("following"),
            "public repos": user.get("public_repos"), "public gists": user.get("public_gists"),
            "created": (user.get("created_at") or "")[:10], "last updated": (user.get("updated_at") or "")[:10],
        },
        "organisations": [o["login"] for o in orgs],
        "emails": email_list,
        "commit names": [n for n, _ in names.most_common() if n],
        "repos": {
            "total": len(repos), "own": len(own_repos), "forks": len(repos) - len(own_repos),
            "stars": sum(r.get("stargazers_count", 0) for r in own_repos),
            "languages": dict(languages.most_common(8)),
            "top": [{"name": r["name"], "stars": r.get("stargazers_count", 0), "language": r.get("language"),
                     "description": (r.get("description") or "")[:150], "url": r["html_url"],
                     "pushed": (r.get("pushed_at") or "")[:10]} for r in top_repos],
        },
        "activity": {
            "samples": len(times),
            "by hour (UTC)": by_hour,
            "by weekday": dict(zip(WEEKDAYS, by_day)),
            "estimated timezone": fmt_offset(estimate) if estimate is not None else None,
            "git timezones": {fmt_offset(o): n for o, n in git_offsets.most_common()},
            "event types": dict(Counter(e["type"] for e in events).most_common()),
        },
        "token used": bool(config.GITHUB_TOKEN),
    }
