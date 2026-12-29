"""Your dashboard on the live address, behind a sign-in page.

  /               the dashboard (sign in first)          /login, /logout   the sign-in page
  /api/overview   what the dashboard shows                /api/run          the dashboard's Run button
  /api/pause, /api/resume                                 the kill switch, from the dashboard

Who may sign in: DASH_EMAIL + DASH_PASSWORD, typed by you into Render's Environment page (and app/.env on your
laptop). Never in the code, never in git, never in a chat. RUN_TOKEN must be set too.
Any of the three missing -> nobody can sign in. Safe by default, like /run.

The sign-in does not open /run: n8n and GitHub still need RUN_TOKEN. The Run button calls the SAME run_core as /run,
so the rate limit, daily caps, pause switch and shadow mode hold for both.

/go-live may replace the HTML in online/ with the student's own screens. Keep these rules:
  1. every screen and every /api call stays behind the sign-in (the guard below does that for this blueprint);
  2. every button that starts a run goes through run_core;
  3. anything that needs the laptop (Claude login, local files, localhost links) is switched off and labelled
     "Only on your computer";
  4. "Demo data" / "Shadow mode" are visible on screen.
"""
import hashlib
import hmac
import os
import time

from flask import Blueprint, jsonify, redirect, request, send_from_directory

ONLINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "online")
COOKIE, HOURS = "desk_session", 12
MAX_FAILED = 10          # wrong passwords per minute, everyone together


def _account():
    return (os.environ.get("DASH_EMAIL", "").strip().lower(), os.environ.get("DASH_PASSWORD", ""),
            os.environ.get("RUN_TOKEN", ""))


def _same(a, b):
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def _sign(expires):
    """Changing the email, the password or RUN_TOKEN signs everyone out."""
    key = hashlib.sha256("\0".join(_account()).encode()).digest()
    return "%d.%s" % (expires, hmac.new(key, b"dashboard:%d" % expires, hashlib.sha256).hexdigest())


def blueprint(cfg, state, store, run_core, today):
    bp = Blueprint("console", __name__)
    failed = []

    def ready():
        return all(_account())

    def signed_in():
        raw = request.cookies.get(COOKIE, "")
        exp = raw.split(".")[0]
        if not (ready() and exp.isascii() and exp.isdigit() and len(exp) < 12):
            return False
        return int(exp) > time.time() and _same(raw, _sign(int(exp)))

    @bp.before_request
    def guard():
        if request.endpoint in ("console.login", "console.login_post"):
            return None
        if signed_in():
            return None
        if request.path.startswith("/api/"):
            return jsonify(error="signed out"), 401
        return redirect("/login")

    @bp.after_request
    def headers(r):
        r.headers["Cache-Control"] = "no-store"
        r.headers["X-Frame-Options"] = "DENY"
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Referrer-Policy"] = "same-origin"
        return r

    def page(message="", code=200):
        with open(os.path.join(ONLINE, "login.html"), encoding="utf-8") as f:
            html = f.read().replace("{{name}}", _escape(cfg()["name"]))
        return html.replace("{{message}}", message), code      # message is always one of our own texts

    def cookie(r, value, age):
        r.set_cookie(COOKIE, value, max_age=age, httponly=True, samesite="Strict", secure=cfg()["env"] == "prod")
        return r

    # ---------------- sign in
    @bp.get("/login")
    def login():
        if not ready():
            return page("Sign-in is not set up yet. Add DASH_EMAIL, DASH_PASSWORD and RUN_TOKEN on the app's "
                        "Environment page in Render (on your laptop: in app/.env).", 503)
        return redirect("/") if signed_in() else page()

    @bp.post("/login")
    def login_post():
        if not ready():
            return login()
        email, password, _ = _account()
        now = time.time()
        failed[:] = [t for t in failed if now - t < 60]
        if len(failed) >= MAX_FAILED:
            return page("Too many wrong tries. Wait a minute and try again.", 429)
        ok = _same(request.form.get("email", "").strip().lower(), email) & _same(request.form.get("password", ""), password)
        if not ok:
            failed.append(now)
            return page("Wrong email or password.", 401)
        return cookie(redirect("/"), _sign(int(now) + HOURS * 3600), HOURS * 3600)

    @bp.post("/logout")
    def logout():
        r = redirect("/login")
        r.delete_cookie(COOKIE)
        return r

    # ---------------- screens
    @bp.get("/")
    def home():
        # Laptop Finder: the owner's panel (built by app/make_panel.py from control_panel.html)
        if os.path.exists(os.path.join(ONLINE, "panel.html")):
            return send_from_directory(ONLINE, "panel.html")
        return send_from_directory(ONLINE, "dashboard.html")

    @bp.get("/runs")
    def runs():
        return send_from_directory(ONLINE, "dashboard.html")

    # ---------------- data
    def ajax_only():
        """Buttons only work from the dashboard's own script, not from a form on another site."""
        return request.headers.get("X-Requested-With") == "dashboard"

    @bp.get("/api/overview")
    def overview():
        c = cfg()
        d = today()
        return jsonify(
            service=c["name"], env=c["env"], paused=state["paused"], shadow=c["shadow"],
            mode="live" if c["key"] else "mock", model=c["model"] if c["key"] else None,
            started_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(store.started_at)),
            remembered=store.size(),
            runs_today=state["day_runs"] if state["day"] == d else 0, runs_cap=c["per_day"],
            tokens_today=state["day_tokens"] if state["day"] == d else 0, tokens_cap=c["tok_day"],
            refused_total=state["refused"],
            results=list(state["results"]),
        )

    @bp.post("/api/run")
    def run():
        if not ajax_only():
            return jsonify(error="use the dashboard"), 400
        body, code = run_core({}, "dashboard")
        return jsonify(body), code

    @bp.post("/api/pause")
    def pause():
        if not ajax_only():
            return jsonify(error="use the dashboard"), 400
        state["paused"] = True
        return jsonify(paused=True)

    @bp.post("/api/resume")
    def resume():
        if not ajax_only():
            return jsonify(error="use the dashboard"), 400
        state["paused"] = False
        return jsonify(paused=False)

    return bp


def _escape(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))
