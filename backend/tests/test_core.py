# Offline unit tests: pure logic and endpoints that make no external network calls.
import io

import pytest
from PIL import Image


# ---------- input validation ----------

def test_domain_validation():
    import validate
    assert validate.domain("https://www.Example.com/path") == "www.example.com"
    assert validate.domain("example.com") == "example.com"
    with pytest.raises(Exception):
        validate.domain("not a domain")
    with pytest.raises(Exception):
        validate.domain("bad_underscore.com")


def test_ip_validation():
    import validate
    assert str(validate.ip("8.8.8.8")) == "8.8.8.8"
    assert validate.ip("999.1.1.1") is None
    assert validate.ip("::1") is not None


# ---------- murmur3 (favicon hash) ----------

def test_murmur3_reference_values():
    from murmur import murmur3_32
    assert murmur3_32(b"") == 0
    assert murmur3_32(b"foo") == -156908512
    assert murmur3_32(b"hello") == 613153351


# ---------- username variants + detection ----------

def test_permutations_handle_name_particles():
    from tools.username import permutations
    v = permutations("Jan Peeters")
    assert "janpeeters" in v and "jan.peeters" in v and "jpeeters" in v
    v2 = permutations("Zoe Van den Broeck")
    assert "zoevandenbroeck" in v2 and "zoebroeck" in v2


def test_detect_status_codes():
    import httpx
    from tools.username import detect
    site = {"check": "status"}
    assert detect(site, httpx.Response(200), "x")[0] == "found"
    assert detect(site, httpx.Response(404), "x")[0] == "not_found"
    assert detect(site, httpx.Response(403), "x")[0] == "error"


# ---------- perceptual hash (PFP) ----------

def _img_bytes(color):
    b = io.BytesIO()
    Image.new("RGB", (64, 64), color).save(b, "PNG")
    return b.getvalue()


def test_dhash_same_image_matches_after_resize():
    from tools.pfp import dhash, distance
    import io as _io
    base = Image.new("RGB", (200, 200))
    for x in range(200):
        for y in range(200):
            base.putpixel((x, y), (x % 256, y % 256, 128))
    big = _io.BytesIO(); base.save(big, "PNG")
    small = _io.BytesIO(); base.resize((80, 80)).save(small, "JPEG", quality=80)
    assert distance(dhash(big.getvalue()), dhash(small.getvalue())) <= 8


# ---------- sun math ----------

def test_sun_events_summer_solstice_leuven():
    from datetime import datetime, timezone
    from tools.geo import sun_events, sun_position
    ev = sun_events(50.88, 4.70, datetime(2024, 6, 21))
    assert ev["sunrise (UTC)"] == "03:28"
    assert ev["sunset (UTC)"] == "19:59"
    pos = sun_position(50.88, 4.70, datetime(2024, 6, 21, 11, 44, tzinfo=timezone.utc))
    assert 61 < pos["altitude"] < 64  # ~62.6 deg
    assert pos["direction"] == "S"


# ---------- email headers (offline) ----------

def test_header_analysis_flags_spoofing(client):
    raw = ("From: Boss <boss@company.com>\n"
           "Return-Path: <attacker@evil.ru>\n"
           "Reply-To: attacker@evil.ru\n"
           "Received: from evil (mail.evil.ru [185.220.101.44]) by mx.company.com; Mon, 1 Jul 2024 09:15:02 +0200\n"
           "Authentication-Results: mx; spf=fail dmarc=fail\n")
    r = client.post("/api/headers", json={"raw": raw})
    j = r.json()
    assert j["origin"]["ip"] == "185.220.101.44"  # not the timestamp
    assert j["auth"]["spf"] == "fail"
    assert any("Return-Path" in f for f in j["flags"])


# ---------- investigation board (offline, temp DB) ----------

def test_board_crud_and_cascade(client):
    cid = client.post("/api/board/cases", json={"name": "Test case"}).json()["id"]
    n1 = client.post(f"/api/board/cases/{cid}/nodes", json={"type": "person", "label": "A"}).json()["id"]
    n2 = client.post(f"/api/board/cases/{cid}/nodes", json={"type": "email", "label": "a@b.com"}).json()["id"]
    client.post(f"/api/board/cases/{cid}/edges", json={"source": n1, "target": n2, "label": "owns"})
    # duplicate edge rejected, self-link rejected
    assert client.post(f"/api/board/cases/{cid}/edges", json={"source": n2, "target": n1}).status_code == 409
    assert client.post(f"/api/board/cases/{cid}/edges", json={"source": n1, "target": n1}).status_code == 400
    full = client.get(f"/api/board/cases/{cid}").json()
    assert len(full["nodes"]) == 2 and len(full["edges"]) == 1
    # deleting a node removes its edge
    client.delete(f"/api/board/nodes/{n2}")
    assert len(client.get(f"/api/board/cases/{cid}").json()["edges"]) == 0
    client.delete(f"/api/board/cases/{cid}")
    assert client.get(f"/api/board/cases/{cid}").status_code == 404


# ---------- breach demo (offline, synthetic) ----------

def test_breach_demo_masks_passwords(client):
    masked = client.get("/api/breach-demo").json()
    assert "•" in masked["personas"][0]["combolist"][0]["password"]
    revealed = client.get("/api/breach-demo?reveal=true").json()
    assert "•" not in revealed["personas"][0]["combolist"][0]["password"]


# ---------- dorks (offline, builds links only) ----------

def test_dorks_detect_and_build(client):
    assert client.get("/api/dorks", params={"target": "example.com"}).json()["kind"] == "domain"
    assert client.get("/api/dorks", params={"target": "a@b.com"}).json()["kind"] == "email"
    assert client.get("/api/dorks", params={"target": "john doe"}).json()["kind"] == "name"


# ---------- email check helpers (offline) ----------

def test_disposable_detection():
    from tools.email_check import is_disposable
    assert is_disposable("mailinator.com")
    assert is_disposable("x.mailinator.com")
    assert not is_disposable("gmail.com")


# ---------- metadata helpers (offline) ----------

def test_gps_degrees_and_magic():
    from tools.metadata import to_degrees, magic_ok
    assert abs(to_degrees((50.0, 52.0, 44.5), "N") - 50.8790) < 0.001
    assert to_degrees((50.0, 52.0, 44.5), "S") < 0
    assert magic_ok(".pdf", b"%PDF-1.7 ...")
    assert not magic_ok(".pdf", b"not a pdf")
