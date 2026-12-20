"""Local helper for the control desk (laptop finder and Renewal Radar).

A web page cannot write files on your computer, so control_panel.html talks to
this helper on 127.0.0.1 only. For each project it does:
  * pause:         creates or removes control/PAUSE (the kill switch, spec 9.5)
  * schedule:      writes control/schedule.json (weekly or off, spec 9.2)
  * digest read:   (Renewal Radar) writes control/digest_read.json, the owner
                   has read the digest; the agent resets its unread count
  * allow starts:  (Renewal Radar) writes control/allow_scheduled.json, the owner
                   resumes scheduled starts after the unread-digest limit

Run it from this folder:
    python control_helper.py
Then open control_panel.html and keep this window open.

Standard library only. It listens on 127.0.0.1, so other computers cannot reach it.
Requests from web pages other than the local control panel are refused.
"""
import json
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

HOST = "127.0.0.1"
PORT = 8765
MAX_BODY = 1024
ALLOWED_FREQUENCIES = {"nightly", "weekly", "off"}

PROJECTS = {
    "laptop": os.path.dirname(os.path.abspath(__file__)),
    "renewal": os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "renewal-radar"
    ),
}
RENEWAL_ONLY = {"/digest-read", "/allow-starts"}


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def control_paths(project):
    base = os.path.normpath(PROJECTS[project])
    control = os.path.join(base, "control")
    return {
        "control": control,
        "pause": os.path.join(control, "PAUSE"),
        "schedule": os.path.join(control, "schedule.json"),
        "digest_read": os.path.join(control, "digest_read.json"),
        "allow": os.path.join(control, "allow_scheduled.json"),
    }


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def current_state(project):
    p = control_paths(project)
    return {
        "project": project,
        "paused": os.path.exists(p["pause"]),
        "schedule": read_json(p["schedule"], {"frequency": "weekly"}),
        "digest_read_pending": os.path.exists(p["digest_read"]),
        "starts_allowed_pending": os.path.exists(p["allow"]),
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "ControlDeskHelper/2.0"

    def origin_ok(self):
        origin = self.headers.get("Origin")
        # Pages opened from disk send "null"; the local helper page sends 127.0.0.1 or localhost.
        return origin is None or origin == "null" or origin.startswith(
            ("http://127.0.0.1:", "http://localhost:")
        )

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        origin = self.headers.get("Origin")
        if origin and self.origin_ok():
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            raise ValueError("Request body missing or too large.")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def route(self):
        parts = urlsplit(self.path)
        path = parts.path.rstrip("/") or "/"
        project = parse_qs(parts.query).get("project", ["laptop"])[0]
        return path, project

    def do_OPTIONS(self):
        if not self.origin_ok():
            return self.send_json(403, {"error": "Origin not allowed."})
        self.send_response(204)
        origin = self.headers.get("Origin")
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        if not self.origin_ok():
            return self.send_json(403, {"error": "Origin not allowed."})
        path, project = self.route()
        if project not in PROJECTS:
            return self.send_json(400, {"error": "Unknown project."})
        if path == "/state":
            return self.send_json(200, current_state(project))
        return self.send_json(404, {"error": "Unknown path."})

    def do_POST(self):
        if not self.origin_ok():
            return self.send_json(403, {"error": "Origin not allowed."})
        path, project = self.route()
        if project not in PROJECTS:
            return self.send_json(400, {"error": "Unknown project."})
        try:
            body = self.read_json_body()
        except (ValueError, UnicodeDecodeError):
            return self.send_json(400, {"error": "Body must be JSON."})
        if path in RENEWAL_ONLY and project != "renewal":
            return self.send_json(400, {"error": "This action applies to Renewal Radar only."})

        p = control_paths(project)
        os.makedirs(p["control"], exist_ok=True)

        if path == "/pause":
            if not isinstance(body.get("paused"), bool):
                return self.send_json(400, {"error": "paused must be true or false."})
            if body["paused"]:
                with open(p["pause"], "w", encoding="utf-8") as f:
                    f.write(f"Paused by owner from control panel at {now_iso()}\n")
            else:
                try:
                    os.remove(p["pause"])
                except FileNotFoundError:
                    pass
            return self.send_json(200, current_state(project))

        if path == "/schedule":
            frequency = body.get("frequency")
            if frequency not in ALLOWED_FREQUENCIES:
                return self.send_json(400, {"error": "frequency must be weekly or off."})
            # Keep start_time and weekday as the owner wrote them; change only frequency.
            schedule = read_json(p["schedule"], {})
            schedule["frequency"] = frequency
            schedule.setdefault("start_time", "03:00" if project == "renewal" else "09:00")
            schedule["changed_by"] = "owner"
            schedule["changed_at"] = now_iso()
            with open(p["schedule"], "w", encoding="utf-8") as f:
                json.dump(schedule, f, indent=2)
                f.write("\n")
            return self.send_json(200, current_state(project))

        if path == "/digest-read":
            with open(p["digest_read"], "w", encoding="utf-8") as f:
                json.dump({"read_by": "owner", "read_at": now_iso()}, f, indent=2)
                f.write("\n")
            return self.send_json(200, current_state(project))

        if path == "/allow-starts":
            with open(p["allow"], "w", encoding="utf-8") as f:
                json.dump({"allowed_by": "owner", "allowed_at": now_iso()}, f, indent=2)
                f.write("\n")
            return self.send_json(200, current_state(project))

        return self.send_json(404, {"error": "Unknown path."})

    def log_message(self, fmt, *args):
        print(f"[{now_iso()}] {self.address_string()} {fmt % args}")


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Control desk helper running on http://{HOST}:{PORT} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
