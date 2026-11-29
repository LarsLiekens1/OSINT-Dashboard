# Photo geolocation helper: for a location and date, work out the sun (sunrise, sunset, noon and
# the sun's position at a time) and the historical weather. This helps verify a photo: do the
# shadows match the time, and was the weather as the photo shows? Sun math is done offline; the
# weather comes from Open-Meteo's free archive (no key).
import math
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Query

import history
import net

router = APIRouter()

RAD = math.pi / 180
OBLIQUITY = 23.4397 * RAD  # axial tilt of the Earth

# Open-Meteo weather codes -> readable text
WEATHER = {0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast", 45: "fog", 48: "rime fog",
           51: "light drizzle", 53: "drizzle", 55: "dense drizzle", 61: "light rain", 63: "rain", 65: "heavy rain",
           71: "light snow", 73: "snow", 75: "heavy snow", 80: "rain showers", 81: "rain showers", 82: "violent showers",
           95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with heavy hail"}


def julian(dt: datetime) -> float:
    return dt.replace(tzinfo=timezone.utc).timestamp() / 86400.0 + 2440587.5


def from_julian(j: float) -> datetime:
    return datetime.fromtimestamp((j - 2440587.5) * 86400.0, timezone.utc)


def solar_noon_and_declination(date: datetime, lon: float):
    # Based on the standard "sunrise equation"
    n = julian(datetime(date.year, date.month, date.day, 12, tzinfo=timezone.utc)) - 2451545.0 + 0.0008
    J = n - lon / 360.0
    M = (357.5291 + 0.98560028 * J) % 360
    Mr = M * RAD
    C = 1.9148 * math.sin(Mr) + 0.0200 * math.sin(2 * Mr) + 0.0003 * math.sin(3 * Mr)
    lam = (M + C + 180 + 102.9372) % 360
    lamr = lam * RAD
    j_transit = 2451545.0 + J + 0.0053 * math.sin(Mr) - 0.0069 * math.sin(2 * lamr)
    decl = math.asin(math.sin(lamr) * math.sin(OBLIQUITY))
    return j_transit, decl, Mr, lamr


def sun_events(lat: float, lon: float, date: datetime) -> dict:
    j_transit, decl, Mr, lamr = solar_noon_and_declination(date, lon)
    latr = lat * RAD
    # hour angle for the sun at -0.833 deg (standard sunrise/sunset altitude incl. refraction)
    cos_w = (math.sin(-0.833 * RAD) - math.sin(latr) * math.sin(decl)) / (math.cos(latr) * math.cos(decl))
    out = {"solar noon (UTC)": from_julian(j_transit).strftime("%H:%M"),
           "sun declination": round(decl / RAD, 2)}
    if cos_w >= 1:
        out["note"] = "Polar night: the sun does not rise on this date."
    elif cos_w <= -1:
        out["note"] = "Midnight sun: the sun does not set on this date."
    else:
        w = math.acos(cos_w) / RAD
        rise = from_julian(j_transit - w / 360.0)
        set_ = from_julian(j_transit + w / 360.0)
        out["sunrise (UTC)"] = rise.strftime("%H:%M")
        out["sunset (UTC)"] = set_.strftime("%H:%M")
        out["day length"] = f"{int((set_ - rise).total_seconds() // 3600)}h {int((set_ - rise).total_seconds() % 3600 // 60)}m"
    return out


def sun_position(lat: float, lon: float, dt: datetime) -> dict:
    # Altitude and azimuth of the sun at a specific UTC moment
    d = julian(dt) - 2451545.0
    M = (357.5291 + 0.98560028 * d) % 360
    Mr = M * RAD
    C = (1.9148 * math.sin(Mr) + 0.0200 * math.sin(2 * Mr) + 0.0003 * math.sin(3 * Mr))
    lam = (M + C + 180 + 102.9372) % 360 * RAD
    decl = math.asin(math.sin(lam) * math.sin(OBLIQUITY))
    ra = math.atan2(math.cos(OBLIQUITY) * math.sin(lam), math.cos(lam))
    sidereal = (280.16 + 360.9856235 * d + lon) * RAD
    H = sidereal - ra
    latr = lat * RAD
    alt = math.asin(math.sin(latr) * math.sin(decl) + math.cos(latr) * math.cos(decl) * math.cos(H))
    az = math.atan2(math.sin(H), math.cos(H) * math.sin(latr) - math.tan(decl) * math.cos(latr))
    az_deg = (az / RAD + 180) % 360  # measured from North, clockwise
    compass = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][round(az_deg / 45) % 8]
    return {"altitude": round(alt / RAD, 1), "azimuth": round(az_deg, 1), "direction": compass,
            "shadow": "sun is below the horizon" if alt < 0 else
                      ("long shadows (low sun)" if alt / RAD < 15 else "short shadows (high sun)")}


async def weather(lat: float, lon: float, date: str) -> dict:
    try:
        d = await net.get_json("https://archive-api.open-meteo.com/v1/archive", timeout=20, params={
            "latitude": lat, "longitude": lon, "start_date": date, "end_date": date, "timezone": "UTC",
            "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum,sunshine_duration"})
    except HTTPException as e:
        return {"error": e.detail}
    day = d.get("daily") or {}
    if not day.get("time"):
        return {"error": "No weather data for that date/place (archive starts in 1940, ends ~5 days ago)."}
    code = (day.get("weathercode") or [None])[0]
    sun_s = (day.get("sunshine_duration") or [None])[0]
    return {
        "conditions": WEATHER.get(code, f"code {code}"),
        "max temp (C)": (day.get("temperature_2m_max") or [None])[0],
        "min temp (C)": (day.get("temperature_2m_min") or [None])[0],
        "precipitation (mm)": (day.get("precipitation_sum") or [None])[0],
        "sunshine (hours)": round(sun_s / 3600, 1) if sun_s else None,
    }


@router.get("/geo")
async def geo_helper(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    date: str = Query(...),
    time: str = Query("12:00"),
):
    try:
        d = datetime.strptime(date, "%Y-%m-%d")
        hh, mm = (int(x) for x in time.split(":"))
        when = d.replace(hour=hh, minute=mm, tzinfo=timezone.utc)
    except (ValueError, TypeError):
        raise HTTPException(400, "Use date YYYY-MM-DD and time HH:MM (UTC).")

    events = sun_events(lat, lon, d)
    position = sun_position(lat, lon, when)
    wx = await weather(lat, lon, date)
    history.add("geo", f"{lat},{lon} {date}", f"{wx.get('conditions', '?')}, sun {position['altitude']}deg")
    return {
        "lat": lat, "lon": lon, "date": date, "time (UTC)": time,
        "sun_events": events,
        "sun_at_time": position,
        "weather": wx,
        "links": {
            "Google Maps": f"https://www.google.com/maps?q={lat},{lon}",
            "Street View": f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={lat},{lon}",
            "Google Earth": f"https://earth.google.com/web/@{lat},{lon},0a,1000d",
            "SunCalc (shadows)": f"https://www.suncalc.org/#/{lat},{lon},15/{date}/{time}",
        },
    }
