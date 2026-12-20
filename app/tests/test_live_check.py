"""The live check (tools/live_check.py) against a real running copy of this app: it must pass a correct
setup and catch the mistakes students make (no sign-in set up, no RUN_TOKEN)."""
import os
import sys
import threading

import pytest
from werkzeug.serving import make_server

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import live_check  # noqa: E402
import server  # noqa: E402


@pytest.fixture
def env(monkeypatch):
    for k in ("RUN_TOKEN", "ANTHROPIC_API_KEY", "MAX_RUNS_PER_MINUTE", "MAX_RUNS_PER_DAY", "MAX_TOKENS_PER_DAY",
              "SHADOW", "DASH_EMAIL", "DASH_PASSWORD", "APP_ENV"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("RUN_TOKEN", "t0ken")
    monkeypatch.setenv("DASH_EMAIL", "owner@example.com")
    monkeypatch.setenv("DASH_PASSWORD", "a-long-test-password")
    live_check.results.clear()
    return monkeypatch


@pytest.fixture
def url():
    srv = make_server("127.0.0.1", 0, server.make_app(), threaded=True)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield "http://127.0.0.1:%d" % srv.server_port
    srv.shutdown()


CHECKER = {"DASH_EMAIL": "owner@example.com", "DASH_PASSWORD": "a-long-test-password", "RUN_TOKEN": "t0ken"}


def test_a_correct_setup_passes_everything(env, url, capsys):
    assert live_check.main([url, "--run", "--wake-seconds", "5"], env=CHECKER) == 0
    out = capsys.readouterr().out
    assert "ALL PASSED" in out and "PASS  the run shows on the dashboard" in out and "FAIL " not in out


def test_without_values_it_checks_like_a_stranger(env, url, capsys):
    assert live_check.main([url, "--run", "--wake-seconds", "5"], env={}) == 0
    out = capsys.readouterr().out
    assert "SKIP  sign in" in out and "SKIP  one run" in out and "PASS  the address opens a sign-in page" in out


def test_it_catches_a_missing_sign_in(env, url, capsys):
    env.delenv("DASH_PASSWORD")
    assert live_check.main([url, "--wake-seconds", "5"], env={}) == 1
    assert "sign-in is not set up" in capsys.readouterr().out


def test_it_catches_a_missing_run_token(env, url, capsys):
    env.delenv("RUN_TOKEN")
    assert live_check.main([url, "--wake-seconds", "5"], env={}) == 1
    assert "RUN_TOKEN is not set on the server" in capsys.readouterr().out


def test_it_catches_a_wrong_password(env, url, capsys):
    assert live_check.main([url, "--wake-seconds", "5"], env={**CHECKER, "DASH_PASSWORD": "wrong"}) == 1
    assert "wrong values, or not set in Render" in capsys.readouterr().out


def test_it_reports_an_app_that_never_answers(env, capsys):
    assert live_check.main(["http://127.0.0.1:9", "--wake-seconds", "1"], env={}) == 1
    assert "FAIL  app answers /healthz" in capsys.readouterr().out
