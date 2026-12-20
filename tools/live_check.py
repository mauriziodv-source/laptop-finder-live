"""Live check (stdlib only): the SAME test set for your laptop and your live address.

    python tools/live_check.py http://localhost:8000            # on your laptop first
    python tools/live_check.py https://my-desk.onrender.com     # then live: both should say ALL PASSED

It checks like a stranger first (no secrets needed): the app wakes, the address opens a sign-in page,
no data and no run without signing in, /run refuses a missing or wrong token, /status shows no results.

Then, only with values you set in THIS terminal (never pasted into a chat, never on the command line):
    PowerShell:  $env:DASH_EMAIL = Read-Host "email"; $env:DASH_PASSWORD = Read-Host "password"
                 $env:RUN_TOKEN = Read-Host "RUN_TOKEN"
    Mac/Linux:   read DASH_EMAIL && read -s DASH_PASSWORD && read -s RUN_TOKEN && export DASH_EMAIL DASH_PASSWORD RUN_TOKEN
  DASH_EMAIL + DASH_PASSWORD  -> signs in and reads the dashboard's data
  RUN_TOKEN + --run           -> starts ONE real run and checks the dashboard shows it.
                                 Free in mock mode; with ANTHROPIC_API_KEY set it costs one run.

Exit code 0 = no FAIL. Finish with the manual checks it prints (phone, a real browser).
"""
import argparse
import http.cookiejar
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

results = []


def report(status, name, detail=""):
    results.append(status)
    print("%-5s %s%s" % (status, name, ("  -> " + detail) if detail else ""))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def make_opener(jar=None, follow=False):
    handlers = [urllib.request.HTTPCookieProcessor(jar if jar is not None else http.cookiejar.CookieJar())]
    if not follow:
        handlers.append(NoRedirect())
    return urllib.request.build_opener(*handlers)


def call(opener, method, url, headers=None, data=None, timeout=60):
    """Returns (status, headers, text). Never raises for HTTP errors."""
    body = None
    if data is not None:
        body = urllib.parse.urlencode(data).encode() if isinstance(data, dict) else data
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.headers, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode("utf-8", "replace")
    except Exception as e:  # no answer at all
        return 0, {}, type(e).__name__


def as_json(text):
    try:
        return json.loads(text)
    except ValueError:
        return None


def main(argv=None, env=None):
    """env: where the checking terminal's values come from (tests pass their own; default os.environ)."""
    env = os.environ if env is None else env
    p = argparse.ArgumentParser(description="Same checks for localhost and your live address.")
    p.add_argument("url")
    p.add_argument("--run", action="store_true", help="start ONE real run (needs RUN_TOKEN in this terminal)")
    p.add_argument("--wake-seconds", type=int, default=180)
    a = p.parse_args(argv)
    base = a.url.rstrip("/")
    local = urllib.parse.urlparse(base).hostname in ("localhost", "127.0.0.1", "::1")
    plain = make_opener()
    print("Live check of %s (%s)\n" % (base, "your laptop" if local else "live address"))

    # 1. Wake up. A sleeping free host answers at once with a 503 "loading" page, so keep asking.
    t0, code, text = time.time(), 0, ""
    while True:
        code, _, text = call(plain, "GET", base + "/healthz", timeout=30)
        if code == 200 and (as_json(text) or {}).get("ok") is True:
            break
        if time.time() - t0 > a.wake_seconds:
            break
        time.sleep(5)
    if code == 200:
        report("PASS", "app answers /healthz", "after %.0f s" % (time.time() - t0))
    else:
        report("FAIL", "app answers /healthz", "status %s after %d s. Check the Render logs." % (code, a.wake_seconds))
        return finish()

    # 2. /status: open, shadow on, prod live, no results in it.
    code, _, text = call(plain, "GET", base + "/status")
    st = as_json(text) or {}
    if code != 200 or "remembered" not in st:
        report("FAIL", "/status opens", "status %s" % code)
    else:
        report("PASS", "/status opens", "service %s, env %s" % (st.get("service"), st.get("env")))
        if not local and st.get("env") != "prod":
            report("WARN", "APP_ENV is prod on the live address", "it is %r: set APP_ENV=prod in Render" % st.get("env"))
        if st.get("service") == "my-desk" and not local:
            report("WARN", "service has its own name", "still 'my-desk': rename it in render.yaml")
        if st.get("shadow") is not True:
            report("WARN", "shadow mode is on", "SHADOW is off: actions are real")
        if "proposals" in text or "result" in st:
            report("FAIL", "/status shows no results", "results are visible without signing in")

    # 3. The address opens a sign-in page, not "Not Found" or raw text.
    code, headers, _ = call(plain, "GET", base + "/")
    loc = (headers.get("Location") or "") if headers else ""
    if code in (301, 302, 303, 307, 308) and "/login" in loc:
        code, _, text = call(plain, "GET", base + "/login")
        if code == 200 and 'id="sign-in"' in text:
            report("PASS", "the address opens a sign-in page")
        elif code == 503:
            report("FAIL", "the address opens a sign-in page",
                   "sign-in is not set up: add DASH_EMAIL, DASH_PASSWORD and RUN_TOKEN (Render > Environment)")
        else:
            report("FAIL", "the address opens a sign-in page", "/login answered %s" % code)
    else:
        report("FAIL", "the address opens a sign-in page", "/ answered %s: no dashboard online" % code)

    # 4. Nothing without signing in or the token.
    code, _, _ = call(plain, "GET", base + "/api/overview")
    report("PASS" if code == 401 else "FAIL", "no dashboard data without signing in", "status %s" % code)
    code, _, _ = call(plain, "POST", base + "/api/run", headers={"X-Requested-With": "dashboard"}, data=b"")
    report("PASS" if code == 401 else "FAIL", "no dashboard run without signing in", "status %s" % code)
    code, _, _ = call(plain, "POST", base + "/run", data=b"{}", headers={"Content-Type": "application/json"})
    if code == 503:
        report("FAIL", "/run refuses a missing token", "RUN_TOKEN is not set on the server")
    else:
        report("PASS" if code == 401 else "FAIL", "/run refuses a missing token", "status %s" % code)
    code, _, _ = call(plain, "POST", base + "/run", data=b"{}",
                      headers={"Content-Type": "application/json", "X-Run-Token": "wrong-" + str(time.time())})
    report("PASS" if code == 401 else "FAIL", "/run refuses a wrong token", "status %s" % code)

    # 5. Sign in (only with values set in this terminal).
    email, password = env.get("DASH_EMAIL", ""), env.get("DASH_PASSWORD", "")
    signed = None
    if email and password:
        jar = http.cookiejar.CookieJar()
        signed = make_opener(jar)
        code, _, _ = call(signed, "POST", base + "/login", data={"email": email, "password": password})
        cookies = list(jar)
        if code == 302 and cookies:
            report("PASS", "sign in with DASH_EMAIL and DASH_PASSWORD")
            if not local and not all(c.secure for c in cookies):
                report("FAIL", "sign-in cookie is Secure", "set APP_ENV=prod in Render")
            code, _, text = call(signed, "GET", base + "/api/overview")
            o = as_json(text) or {}
            if code == 200 and "results" in o:
                report("PASS", "dashboard data after signing in",
                       "%s, shadow %s, %d runs today" % ("Demo data (mock)" if o.get("mode") == "mock" else "LIVE API",
                                                         o.get("shadow"), o.get("runs_today", 0)))
            else:
                report("FAIL", "dashboard data after signing in", "status %s" % code)
                signed = None
        else:
            report("FAIL", "sign in with DASH_EMAIL and DASH_PASSWORD", "status %s (wrong values, or not set in Render)" % code)
            signed = None
    else:
        report("SKIP", "sign in", "set DASH_EMAIL and DASH_PASSWORD in this terminal to check it")

    # 6. One real run, and the dashboard shows it.
    token = env.get("RUN_TOKEN", "")
    if a.run and token:
        code, _, text = call(plain, "POST", base + "/run", data=b"{}", timeout=120,
                             headers={"Content-Type": "application/json", "X-Run-Token": token, "X-Run-Source": "live-check"})
        body = as_json(text) or {}
        if code == 200 and body.get("ok"):
            report("PASS", "one run with RUN_TOKEN", "%s mode: %s" % (body.get("mode"), str(body.get("summary", ""))[:80]))
            if signed:
                code, _, text = call(signed, "GET", base + "/api/overview")
                first = ((as_json(text) or {}).get("results") or [{}])[0]
                report("PASS" if first.get("source") == "live-check" else "FAIL", "the run shows on the dashboard")
            else:
                code, _, text = call(plain, "GET", base + "/status")
                first = ((as_json(text) or {}).get("recent") or [{}])[0]
                report("PASS" if first.get("source") == "live-check" else "FAIL", "the run shows on /status")
        else:
            report("FAIL", "one run with RUN_TOKEN", "status %s %s" % (code, body.get("error", "")))
    elif a.run:
        report("SKIP", "one run", "set RUN_TOKEN in this terminal first")
    else:
        report("SKIP", "one run", "add --run to start one (free in mock mode)")
    return finish(base)


def finish(base=None):
    fails = results.count("FAIL")
    print("\n%s: %d passed, %d failed, %d warnings, %d skipped" % (
        "ALL PASSED" if not fails else "NOT READY", results.count("PASS"), fails, results.count("WARN"), results.count("SKIP")))
    if base and not fails:
        print("\nNow check by hand, like a user:\n"
              "  [ ] open %s on your PHONE, sign in, press Run now, see the result\n"
              "  [ ] every button works, or says 'Only on your computer'\n"
              "  [ ] 'Demo data' / 'Shadow mode' are visible\n"
              "  [ ] a run started by n8n shows on the dashboard with the source n8n" % base)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
