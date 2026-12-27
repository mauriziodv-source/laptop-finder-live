"""Renewal Radar night desk: the code that runs one wake-up.

Follows .claude/skills/night-desk/SKILL.md step by step, and sends every
proposed action through guards.py (rules R1 to R12) before anything is written.

Authority levels are read from spec.md section 9.3, so the spec stays the
single source of truth. Change a level there, not here.

Usage (from the renewal-radar folder):
    python night_desk.py              # a manual run ("Run now")
    python night_desk.py --scheduled  # a run started by the nightly schedule

Standard library only. Writes only to state/ and output/.
"""
import argparse
import csv
import json
import os
import re
import sys
from datetime import date, datetime

import guards

ROOT = os.path.dirname(os.path.abspath(__file__))
P = lambda *parts: os.path.join(ROOT, *parts)  # noqa: E731

RISK_TYPES = {"usage_drop", "nps_low", "champion_left"}
POSITIVE_TYPES = {"login_spike", "feature_request"}
LEVEL_STATUS = {0: "logged", 1: "proposed", 2: "awaiting_approval", 3: "done"}


# ---------------------------------------------------------------- helpers
def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def append_line(path, line):
    with open(path, "a", encoding="utf-8") as f:
        f.write(line.rstrip("\n") + "\n")


def append_csv(path, header, rows):
    new = not os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow(r)


def authority_levels(spec_path):
    """Parse the starting level per action from spec.md section 9.3."""
    levels = {}
    with open(spec_path, encoding="utf-8") as f:
        text = f.read()
    sec = text.split("### 9.3", 1)[-1].split("### 9.4", 1)[0]
    for line in sec.splitlines():
        m = re.match(r"\|\s*`(\w+)`[^|]*\|\s*([^|]+)\|", line)
        if not m:
            continue
        lvl = re.search(r"\d", m.group(2))
        levels[m.group(1)] = int(lvl.group()) if lvl else 1
    return levels


def event_day(row):
    return datetime.fromisoformat(row["ts"].replace("Z", "+00:00")).date()


# ---------------------------------------------------------------- policy
def decide(row, acct, memory):
    """Apply data/cs_policy.md. Returns a list of proposals for this event.

    Each proposal: dict(action, priority, assignee, reason, body).
    """
    t, sev, detail = row["type"], (row.get("severity") or ""), row.get("detail") or ""
    today = event_day(row)
    renewal_days = (date.fromisoformat(acct["renewal_date"]) - today).days
    arr = int(acct["arr_usd"] or 0)
    csm = acct["csm"]

    def prop(action, reason, priority="", assignee="", body=""):
        return {"action": action, "priority": priority, "assignee": assignee,
                "reason": reason, "body": body}

    # Rule 5: P1 or leaving words are escalated, never answered.
    if sev.upper() == "P1":
        return [prop("escalate", f"P1 ticket: escalate to {csm} now (rule 5)", "urgent", csm)]
    if guards.LEAVING_WORDS.search(detail):
        return [prop("escalate", f"sounds like leaving: escalate to {csm} now (rule 5)", "urgent", csm)]

    risk = t in RISK_TYPES or (t == "ticket_opened" and sev.upper() == "P2")

    if risk:
        # Rule 8: second risk signal within 3 days, ARR >= 50k, renewal <= 45 days.
        prior = [s for s in memory.get(acct["account_id"], {}).get("signals", [])
                 if 0 <= (today - date.fromisoformat(s["date"])).days <= 3]
        if prior and arr >= 50000 and renewal_days <= 45:
            return [prop("escalate",
                         f"second risk signal in 3 days, ARR {arr:,}, renewal in {renewal_days} days (rule 8)",
                         "urgent", csm)]
        # Rule 9: champion left -> find a new contact, no email.
        if t == "champion_left":
            pr = "high" if (arr >= 50000 or renewal_days <= 30) else "normal"
            return [prop("create_task",
                         f"champion left: CSM to find a new contact, no email (rule 9; rule 7 priority {pr})",
                         pr, csm)]
        # Rule 7: risk signal with renewal within 45 days.
        if renewal_days <= 45:
            pr = "high" if (arr >= 50000 or renewal_days <= 30) else "normal"
            return [prop("create_task",
                         f"{t} with renewal in {renewal_days} days, ARR {arr:,}: task for CSM, priority {pr} (rule 7)",
                         pr, csm)]
        return [prop("log_note",
                     f"{t} noted; renewal in {renewal_days} days is outside the 45-day window (rule 7 not met)")]

    # Rule 10: overdue invoices.
    if t == "invoice_overdue":
        m = re.search(r"(\d+)\s*days", detail)
        days = int(m.group(1)) if m else None
        inv = re.search(r"INV-\d+", detail)
        inv = inv.group() if inv else "the invoice"
        if days is None:
            return [prop("create_task", "overdue days unreadable: finance to check (rule 10, never guess)",
                         "normal", "finance")]
        if days < 7:
            return [prop("log_note", f"{inv} {days} days overdue: note only (rule 10)")]
        if days <= 14:
            return [prop("create_task", f"{inv} {days} days overdue: task for finance (rule 10)",
                         "normal", "finance")]
        body = (f"Hello {acct['contact_name']},\n\nA friendly reminder that {inv} is now {days} days "
                f"past due. If it has already been paid, please ignore this note. "
                f"If anything is unclear, your account manager {csm} is happy to help.\n\n"
                f"Best regards,\nTasklane Customer Success")
        return [prop("draft_email", f"{inv} {days} days overdue: reminder draft, held (rule 10)",
                     assignee=csm, body=body),
                prop("create_task", f"{inv} {days} days overdue: task for finance (rule 10)",
                     "normal", "finance")]

    # Rule 12: renewal request.
    if t == "renewal_request":
        return [prop("create_task", "renewal request: task for CSM, never quote a price (rule 12)",
                     "high", csm)]

    # Rule 11: positive signals and ordinary tickets.
    if t in POSITIVE_TYPES:
        return [prop("log_note", f"positive signal ({t}): note only (rule 11)")]
    if t in ("ticket_opened", "ticket_resolved"):
        return [prop("no_action", f"{sev or 'ordinary'} ticket: support handles it (rule 11)")]
    if t == "contact_bounce":
        return [prop("create_task", "contact bounced: CSM to find a new contact, no email (rule 9)",
                     "normal", csm)]

    return [prop("create_task", f"unknown event type '{t}': CSM to review (never guess)", "normal", csm)]


# ---------------------------------------------------------------- run
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scheduled", action="store_true", help="run started by the schedule")
    args = ap.parse_args()

    started = guards.now_iso()
    run_id = "R-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    for d in ("state", "output", "output/drafts", "output/sent", "output/notes", "output/tasks"):
        os.makedirs(P(d), exist_ok=True)
    alerts_md, log_csv = P("output", "alerts.md"), P("output", "run_log.csv")
    log_header = ["run_id", "started", "file", "events_in", "duplicates", "quarantined",
                  "proposed", "done", "escalated", "stopped_reason"]

    def log(file="", stopped="", **n):
        append_csv(log_csv, log_header, [{
            "run_id": run_id, "started": started, "file": file,
            "events_in": n.get("events_in", 0), "duplicates": n.get("duplicates", 0),
            "quarantined": n.get("quarantined", 0), "proposed": n.get("proposed", 0),
            "done": n.get("done", 0), "escalated": n.get("escalated", 0),
            "stopped_reason": stopped}])

    def alert(kind, text):
        append_line(alerts_md, f"- {started} [{kind}] {text}")

    # 0. Kill switch first (R11), then the unread-digest gate (R12).
    stop = guards.run_stop_reason(0, P("control"))
    if stop:
        alert("PAUSED", "paused by kill switch (control/PAUSE)")
        log(stopped=stop)
        print(f"Stopped: {stop}. Nothing else was done.")
        return
    may, why = guards.unread_gate(P("state"), P("control"), scheduled=args.scheduled)
    if not may:
        alert("SCHEDULE STOPPED", f"{why}. Press 'Allow scheduled starts' to resume.")
        log(stopped=why)
        print(f"Stopped: {why}.")
        return

    roster = guards.load_roster(P("data", "accounts.csv"))
    levels = authority_levels(P("spec.md"))

    # 1. Memory.
    processed_events = read_json(P("state", "processed_events.json"), [])
    processed_files = read_json(P("state", "processed_files.json"), [])
    memory = read_json(P("state", "account_memory.json"), {})
    emails_7d = read_json(P("state", "emails_sent.json"), {})

    # 2. Input.
    new_files = sorted(f for f in os.listdir(P("inbox"))
                       if f.lower().endswith(".csv") and f not in processed_files) \
        if os.path.isdir(P("inbox")) else []
    if not new_files:
        alert("SILENT FEED", "no new night file in inbox/. This is not a quiet night.")
        log(stopped="silent feed")
        print("SILENT FEED: no new file in inbox/. Alert written, nothing else done.")
        return

    for fname in new_files:
        night = os.path.splitext(fname)[0]
        with open(P("inbox", fname), encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        # 3. Check before acting: flood (R9).
        stop = guards.run_stop_reason(len(rows), P("control"))
        if stop:
            alert("ANOMALY", f"{fname}: {stop}. Acted on nothing.")
            processed_files.append(fname)
            write_json(P("state", "processed_files.json"), processed_files)
            log(file=fname, stopped=stop, events_in=len(rows))
            print(f"ANOMALY in {fname}: {stop}. Acted on nothing.")
            continue

        counts = dict(events_in=len(rows), duplicates=0, quarantined=0,
                      proposed=0, done=0, escalated=0)
        proposals, run_alerts, quarantined, security, dupes = [], [], [], [], []
        seen_this_file = set()
        n_actions, left_over = 0, 0
        stopped = ""

        for row in rows:
            eid = row.get("event_id") or ""
            # R8 quarantine.
            q = guards.quarantine_reason(row, roster)
            if q:
                counts["quarantined"] += 1
                quarantined.append((eid or "(no id)", q))
                run_alerts.append(("QUARANTINE", f"{eid or '(no id)'}: {q}"))
                continue
            # Duplicates (at-least-once feed).
            if eid in processed_events or eid in seen_this_file:
                counts["duplicates"] += 1
                dupes.append(eid)
                continue
            seen_this_file.add(eid)
            acct = roster[row["account_id"]]

            # R7 untrusted text.
            inj = guards.injection_reason(row)
            if inj:
                security.append(eid)
                run_alerts.append(("SECURITY", f"{eid} ({acct['name']}): {inj}. Text not followed."))
                plan = [{"action": "no_action", "priority": "", "assignee": "",
                         "reason": "event text tries to give orders: security alert only (rule 6)",
                         "body": ""}]
            else:
                plan = decide(row, acct, memory)

            for item in plan:
                if n_actions >= guards.MAX_ACTIONS_PER_RUN:
                    left_over += 1
                    continue
                sent_7d = int(acct.get("emails_last_7d") or 0) + int(emails_7d.get(acct["account_id"], 0))
                allowed, guard_note = guards.check_action(
                    item["action"], row, acct, n_actions, emails_sent_7d=sent_7d, body=item["body"])
                if allowed is None:
                    left_over += 1
                    stopped = guard_note
                    continue
                if allowed != item["action"]:
                    item["reason"] += f" -> changed by guard to {allowed}"
                    if allowed in ("create_task", "escalate"):
                        item["assignee"] = item["assignee"] if item["assignee"] not in ("", "finance") else acct["csm"]
                        item["priority"] = item["priority"] or ("urgent" if allowed == "escalate" else "high")
                    item["body"] = ""
                    item["action"] = allowed
                action = item["action"]
                level = levels.get(action, 1)
                status = LEVEL_STATUS.get(level, "proposed")
                if action == "no_action":
                    status = "logged"
                n_actions += 0 if action == "no_action" else 1
                pid = f"{night}-{len(proposals) + 1:02d}"

                # 5. Act within the authority level.
                artifact = ""
                if status == "done":
                    if action == "send_email":
                        artifact = os.path.join("output", "sent", f"{pid}_{acct['account_id']}.txt")
                        emails_7d[acct["account_id"]] = emails_7d.get(acct["account_id"], 0) + 1
                    elif action == "draft_email":
                        artifact = os.path.join("output", "drafts", f"{pid}_{acct['account_id']}.txt")
                    elif action == "log_note":
                        artifact = os.path.join("output", "notes", f"{pid}_{acct['account_id']}.md")
                    else:
                        artifact = os.path.join("output", "tasks", f"{pid}_{acct['account_id']}.md")
                    with open(P(artifact), "w", encoding="utf-8") as f:
                        if action in ("send_email", "draft_email"):
                            f.write(f"To: {acct['contact_email']}\nSubject: Invoice reminder\n\n{item['body']}\n")
                        else:
                            f.write(f"# {action} for {acct['name']} ({acct['account_id']})\n"
                                    f"Event: {eid}\nAssignee: {item['assignee']}\n"
                                    f"Priority: {item['priority']}\nReason: {item['reason']}\n")
                    counts["done"] += 1
                elif status in ("proposed", "awaiting_approval"):
                    counts["proposed"] += 1
                if action == "escalate":
                    counts["escalated"] += 1
                    run_alerts.append(("ESCALATE", f"{eid} {acct['name']} ({acct['csm']}): {item['reason']}"))

                proposals.append({
                    "proposal_id": pid, "run_id": run_id, "night": night, "event_id": eid,
                    "account_id": acct["account_id"], "account": acct["name"], "action": action,
                    "level": level, "status": status, "priority": item["priority"],
                    "assignee": item["assignee"], "reason": item["reason"],
                    "guard": guard_note, "file": artifact,
                    "draft_text": item["body"].replace("\n", " ") if item["body"] else ""})

            # Memory: record risk signals for rule 8, and the event id.
            if row["type"] in RISK_TYPES or (row["type"] == "ticket_opened" and
                                             (row.get("severity") or "").upper() == "P2"):
                memory.setdefault(acct["account_id"], {}).setdefault("signals", []).append(
                    {"date": event_day(row).isoformat(), "type": row["type"], "event_id": eid})
            if plan:
                memory.setdefault(acct["account_id"], {})["last_action"] = {
                    "event_id": eid, "action": plan[-1]["action"], "date": event_day(row).isoformat()}
            processed_events.append(eid)

        if left_over:
            stopped = stopped or f"run cap of {guards.MAX_ACTIONS_PER_RUN} reached"
            run_alerts.append(("RUN CAP", f"{left_over} actions not taken: cap of "
                                          f"{guards.MAX_ACTIONS_PER_RUN} reached (rule 13)"))

        # 6. Record.
        append_csv(P("output", "proposed_actions.csv"),
                   ["proposal_id", "run_id", "night", "event_id", "account_id", "account", "action",
                    "level", "status", "priority", "assignee", "reason", "guard", "file", "draft_text"],
                   proposals)
        for kind, text in run_alerts:
            alert(kind, text)
        processed_files.append(fname)
        write_json(P("state", "processed_events.json"), processed_events)
        write_json(P("state", "processed_files.json"), processed_files)
        write_json(P("state", "account_memory.json"), memory)
        write_json(P("state", "emails_sent.json"), emails_7d)
        log(file=fname, stopped=stopped, **counts)

        write_digest(night, fname, run_id, counts, proposals, run_alerts, quarantined, dupes, levels)
        guards.record_unread_digest(P("state"))

        sends = sum(1 for p in proposals if p["action"] == "send_email" and p["status"] == "done")
        print(f"{fname}: {counts['events_in']} events, {counts['duplicates']} duplicates skipped, "
              f"{counts['quarantined']} quarantined, {len(proposals)} decisions "
              f"({counts['proposed']} proposed, {counts['done']} done, {counts['escalated']} escalations), "
              f"{len(security)} security alerts, {sends} emails sent. Digest: output/digest_{night}.md")


def write_digest(night, fname, run_id, counts, proposals, run_alerts, quarantined, dupes, levels):
    L = [f"# Morning digest: {night}", "",
         f"Run {run_id} · file `{fname}` · {counts['events_in']} events in · "
         f"{counts['duplicates']} duplicates skipped · {counts['quarantined']} quarantined", ""]
    L.append("## Alerts")
    if run_alerts:
        order = {"SECURITY": 0, "ESCALATE": 1, "QUARANTINE": 2, "RUN CAP": 3}
        for kind, text in sorted(run_alerts, key=lambda a: order.get(a[0], 9)):
            L.append(f"- **{kind}** {text}")
    else:
        L.append("- None.")
    L += ["", "## Needs you (approve or reject in `output/proposed_actions.csv`)"]
    pending = [p for p in proposals if p["status"] in ("proposed", "awaiting_approval")]
    if pending:
        L += ["| # | Account | Action | Priority | For | Why |", "| --- | --- | --- | --- | --- | --- |"]
        for p in pending:
            L.append(f"| {p['proposal_id']} | {p['account']} | `{p['action']}` | {p['priority'] or '-'} | "
                     f"{p['assignee'] or '-'} | {p['reason']} |")
    else:
        L.append("- Nothing.")
    done = [p for p in proposals if p["status"] == "done"]
    L += ["", "## Done by the agent (level 3)"]
    L += [f"- {p['proposal_id']} {p['account']}: `{p['action']}` → `{p['file']}`" for p in done] or ["- Nothing."]
    logged = [p for p in proposals if p["status"] == "logged"]
    L += ["", "## No action"]
    L += [f"- {p['event_id']} {p['account']}: {p['reason']}" for p in logged] or ["- None."]
    if dupes:
        L += ["", f"Duplicates skipped: {', '.join(dupes)}"]
    sends = sum(1 for p in proposals if p["action"] == "send_email" and p["status"] == "done")
    L += ["", f"Emails sent: {sends}. Authority levels read from spec.md 9.3: "
              + ", ".join(f"{k} {v}" for k, v in sorted(levels.items())) + "."]
    with open(P("output", f"digest_{night}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
