"""The dashboard on the live address: sign-in first, same limits as /run, no secrets on screen."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import server  # noqa: E402

AJAX = {"X-Requested-With": "dashboard"}
H = {"X-Run-Token": "t0ken"}


class Clock:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


@pytest.fixture
def env(monkeypatch):
    for k in ("RUN_TOKEN", "ANTHROPIC_API_KEY", "MAX_RUNS_PER_MINUTE", "MAX_RUNS_PER_DAY", "MAX_TOKENS_PER_DAY",
              "SHADOW", "DASH_EMAIL", "DASH_PASSWORD", "APP_ENV"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("RUN_TOKEN", "t0ken")
    monkeypatch.setenv("DASH_EMAIL", "Owner@Example.com")
    monkeypatch.setenv("DASH_PASSWORD", "a-long-test-password")
    return monkeypatch


def client(clock=None):
    return server.make_app(now=clock or Clock()).test_client()


def signed_in(c):
    r = c.post("/login", data={"email": "owner@example.com ", "password": "a-long-test-password"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/")
    return c


def test_home_sends_you_to_sign_in(env):
    r = client().get("/")
    assert r.status_code == 302 and r.headers["Location"].endswith("/login")
    page = client().get("/login")
    assert page.status_code == 200 and b'id="sign-in"' in page.data


def test_no_data_without_sign_in(env):
    c = client()
    for path in ("/api/overview",):
        assert c.get(path).status_code == 401
    for path in ("/api/run", "/api/pause", "/api/resume"):
        assert c.post(path, headers=AJAX).status_code == 401


def test_sign_in_is_off_until_all_three_values_are_set(env):
    for missing in ("DASH_EMAIL", "DASH_PASSWORD", "RUN_TOKEN"):
        env.setenv("RUN_TOKEN", "t0ken"); env.setenv("DASH_EMAIL", "owner@example.com"); env.setenv("DASH_PASSWORD", "pw-pw-pw")
        env.delenv(missing)
        c = client()
        assert c.get("/login").status_code == 503
        assert c.post("/login", data={"email": "owner@example.com", "password": "pw-pw-pw"}).status_code == 503
        assert c.get("/api/overview").status_code == 401


def test_wrong_password_and_lockout(env):
    c = client()
    assert c.post("/login", data={"email": "owner@example.com", "password": "nope"}).status_code == 401
    for _ in range(9):
        c.post("/login", data={"email": "owner@example.com", "password": "nope"})
    assert c.post("/login", data={"email": "owner@example.com", "password": "a-long-test-password"}).status_code == 429


def test_signed_in_sees_the_dashboard_and_data(env):
    c = signed_in(client())
    assert b"Run now" in c.get("/").data
    o = c.get("/api/overview").json
    assert o["mode"] == "mock" and o["shadow"] is True and o["results"] == []


def test_run_button_works_and_shows_its_result(env):
    c = signed_in(client())
    r = c.post("/api/run", headers=AJAX)
    assert r.status_code == 200 and r.json["handled"] == 2
    o = c.get("/api/overview").json
    assert o["runs_today"] == 1 and o["results"][0]["source"] == "dashboard"
    assert o["results"][0]["result"]["proposals"]


def test_run_button_needs_the_dashboards_own_script(env):
    c = signed_in(client())
    assert c.post("/api/run").status_code == 400          # a plain form post from another site


def test_runs_from_n8n_appear_on_the_dashboard(env):
    c = signed_in(client())
    assert c.post("/run", headers={**H, "X-Run-Source": "n8n"}).status_code == 200
    assert c.post("/run", headers={**H, "X-Run-Source": "<script>"}).status_code == 200
    sources = [r["source"] for r in c.get("/api/overview").json["results"]]
    assert sources == ["api", "n8n"]


def test_dashboard_and_run_share_the_same_daily_cap(env):
    env.setenv("MAX_RUNS_PER_DAY", "2")
    clock = Clock()
    c = signed_in(client(clock))
    assert c.post("/run", headers=H).status_code == 200
    clock.t += 61
    assert c.post("/api/run", headers=AJAX).status_code == 200
    clock.t += 61
    assert c.post("/api/run", headers=AJAX).status_code == 429
    assert c.post("/run", headers=H).status_code == 429


def test_pause_from_the_dashboard_stops_n8n_too(env):
    c = signed_in(client())
    assert c.post("/api/pause", headers=AJAX).json == {"paused": True}
    assert c.post("/run", headers=H).status_code == 423
    assert c.post("/api/run", headers=AJAX).status_code == 423
    c.post("/api/resume", headers=AJAX)
    assert c.post("/run", headers=H).status_code == 200


def test_changing_the_password_signs_everyone_out(env):
    c = signed_in(client())
    env.setenv("DASH_PASSWORD", "a-new-password")
    assert c.get("/api/overview").status_code == 401


def test_secure_cookie_in_prod(env):
    env.setenv("APP_ENV", "prod")
    r = client().post("/login", data={"email": "owner@example.com", "password": "a-long-test-password"})
    cookie = r.headers["Set-Cookie"]
    assert "Secure" in cookie and "HttpOnly" in cookie and "SameSite=Strict" in cookie


def test_no_secret_on_any_screen(env):
    c = signed_in(client())
    c.post("/api/run", headers=AJAX)
    for path in ("/", "/api/overview", "/status", "/login"):
        body = c.get(path).get_data(as_text=True)
        assert "t0ken" not in body and "a-long-test-password" not in body


def test_status_stays_open_and_without_results(env):
    c = signed_in(client())
    c.post("/run", headers=H, json={"events": [{"id": "z", "text": "SECRET-CUSTOMER-TEXT"}]})
    other = client()                                   # not signed in
    body = c.get("/status").get_data(as_text=True)
    assert "SECRET-CUSTOMER-TEXT" not in body and "proposals" not in body
    assert other.get("/healthz").status_code == 200
