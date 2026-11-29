# Discord OSINT: read public Discord information without logging in.
# What is possible WITHOUT a bot token (and ToS-friendly, since these are public endpoints):
#  - A Discord ID ("snowflake") mathematically contains its creation date.
#  - An invite link reveals the server: name, member counts, boost level, verification...
#  - A server's widget (if the admin enabled it) lists the currently online members and channels.
# What is NOT possible for free / without breaking the rules: reading an arbitrary user's profile,
# their servers, or message history. That needs a bot inside the server, so it is not built here.
import re
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, HTTPException, Query

import config
import history
import net

router = APIRouter()

API = "https://discord.com/api/v10"
DISCORD_EPOCH = 1420070400000  # 2015-01-01 in milliseconds
SNOWFLAKE_RE = re.compile(r"^\d{17,20}$")
INVITE_RE = re.compile(r"(?:discord(?:app)?\.com/invite/|discord\.gg/)([A-Za-z0-9-]{2,25})$|^([A-Za-z0-9-]{2,25})$")
VERIFICATION = {0: "none", 1: "low (verified email)", 2: "medium (registered >5 min)",
                3: "high (member >10 min)", 4: "highest (verified phone)"}


def snowflake_info(sid: str) -> dict:
    # Every Discord ID encodes its creation time in the top 42 bits
    n = int(sid)
    ms = (n >> 22) + DISCORD_EPOCH
    created = datetime.fromtimestamp(ms / 1000, timezone.utc)
    age_days = (datetime.now(timezone.utc) - created).days
    return {
        "id": sid,
        "created (UTC)": created.strftime("%Y-%m-%d %H:%M:%S"),
        "age": f"{age_days // 365} years, {age_days % 365} days",
        "worker id": (n & 0x3E0000) >> 17,       # internal: which Discord server generated the ID
        "process id": (n & 0x1F000) >> 12,
        "increment": n & 0xFFF,                   # how many IDs that worker had made that millisecond
    }


def icon_url(guild_id: str, icon_hash: str | None) -> str | None:
    if not icon_hash:
        return None
    ext = "gif" if icon_hash.startswith("a_") else "png"
    return f"https://cdn.discordapp.com/icons/{guild_id}/{icon_hash}.{ext}?size=128"


async def invite_info(client: httpx.AsyncClient, code: str) -> dict:
    # Public invite endpoint: no authentication required
    r = await client.get(f"{API}/invites/{code}", params={"with_counts": "true", "with_expiration": "true"})
    if r.status_code == 404:
        raise HTTPException(404, "Unknown or expired Discord invite.")
    if r.status_code == 429:
        raise HTTPException(429, "Discord rate limit reached. Wait a moment and try again.")
    if r.status_code != 200:
        raise HTTPException(502, f"Discord returned an error (HTTP {r.status_code}).")
    d = r.json()
    g = d.get("guild") or {}
    gid = g.get("id") or d.get("guild_id")
    channel = d.get("channel") or {}
    return {
        "invite code": d.get("code"),
        "expires": d.get("expires_at") or "never",
        "points to channel": f"#{channel.get('name')}" if channel.get("name") else None,
        "server": {
            "name": g.get("name"),
            "id": gid,
            "created (UTC)": snowflake_info(gid)["created (UTC)"] if gid else None,
            "description": g.get("description"),
            "members": d.get("approximate_member_count"),
            "online now": d.get("approximate_presence_count"),
            "verification level": VERIFICATION.get(g.get("verification_level"), g.get("verification_level")),
            "boosts": g.get("premium_subscription_count"),
            "boost tier": g.get("premium_tier"),
            "vanity url": g.get("vanity_url_code"),
            "nsfw": g.get("nsfw"),
            "features": g.get("features") or [],
            "icon": icon_url(gid, g.get("icon")),
        },
        "guild_id": gid,
    }


async def widget_info(client: httpx.AsyncClient, guild_id: str) -> dict | None:
    # Server widget: only works if an admin enabled it. Shows who is online right now.
    try:
        r = await client.get(f"{API}/guilds/{guild_id}/widget.json")
    except httpx.HTTPError:
        return None
    if r.status_code != 200:
        return None  # widget disabled (403) or server not found
    d = r.json()
    members = [{"name": m.get("username"), "status": m.get("status")} for m in d.get("members", [])]
    return {
        "enabled": True,
        "online count": d.get("presence_count"),
        "instant invite": d.get("instant_invite"),
        "channels": [c.get("name") for c in d.get("channels", [])],
        "online members (sample)": members[:100],
        "note": "The widget shows a sample of online members (max 100) because the admin enabled it.",
    }


@router.get("/discord")
async def discord_lookup(query: str = Query(..., max_length=120)):
    q = query.strip()

    # Case 1: a plain ID (user, server or message snowflake)
    if SNOWFLAKE_RE.fullmatch(q):
        result = {"input": "Discord ID (snowflake)", "snowflake": snowflake_info(q)}
        # It might also be a server ID with a public widget
        async with net.client(timeout=12) as client:
            widget = await widget_info(client, q)
        if widget:
            result["widget"] = widget
            result["input"] = "Discord server ID"
        history.add("discord", q, "snowflake" + (" + widget" if widget else ""))
        return result

    # Case 2: an invite code or link
    m = INVITE_RE.search(q)
    code = (m.group(1) or m.group(2)) if m else None
    if not code:
        raise HTTPException(400, "Enter a Discord ID (numbers), an invite code or a discord.gg/... link.")

    async with net.client(timeout=12) as client:
        info = await invite_info(client, code)
        widget = await widget_info(client, info["guild_id"]) if info["guild_id"] else None
    gid = info.pop("guild_id")
    result = {"input": "Discord invite", **info}
    if widget:
        result["widget"] = widget
    history.add("discord", q, f"invite -> {info['server'].get('name')}")
    return result
