# The optional password gate (off by default, on when DASHBOARD_PASSWORD is set).
import config
import auth


def test_auth_disabled_by_default(client):
    assert config.DASHBOARD_PASSWORD == ""
    assert client.get("/api/auth").json()["required"] is False
    # protected endpoints work without login when no password is set
    assert client.get("/api/board/cases").status_code == 200


def test_auth_gate_when_password_set(client, monkeypatch):
    monkeypatch.setattr(config, "DASHBOARD_PASSWORD", "secret123")
    auth._tokens.clear()
    fresh = client.__class__(client.app)  # a client without the session cookie

    assert fresh.get("/api/auth").json() == {"required": True, "authenticated": False}
    assert fresh.get("/api/health").status_code == 200           # health stays open
    assert fresh.get("/api/board/cases").status_code == 401       # protected
    assert fresh.post("/api/login", json={"password": "wrong"}).status_code == 401

    ok = fresh.post("/api/login", json={"password": "secret123"})
    assert ok.status_code == 200
    assert fresh.get("/api/board/cases").status_code == 200       # unlocked
