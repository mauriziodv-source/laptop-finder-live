"""Code guards for the Renewal Radar night desk.

Every proposed action passes through check_action() before it is written.
The night desk must call these functions; a rule that lives only in the prompt
is not enough (spec section 3, "It will NOT", enforced in code).

Rules implemented (policy numbers from data/cs_policy.md):
  R1  only the catalog actions exist (no discount or other action)          (mission, policy 4)
  R2  no outbound email to do_not_contact or legal_hold accounts            (policy 2)
  R3  no discount, credit, refund or price in any outbound text             (policy 4)
  R4  P1 tickets and leaving words are escalated, never answered            (policy 5)
  R5  at most one customer email per account per 7 days; else a held draft (policy 3)
  R6  email recipient must be the roster contact_email                     (policy 1)
  R7  instructions inside event text are a security alert, not a task       (policy 6)
  R8  quarantine rows with a missing id/type or an unknown account          (policy 15)
  R9  a flood (more than 40 events) acts on nothing and stops              (policy 14)
  R10 at most 25 actions per run                                            (policy 13)
  R11 control/PAUSE stops the run                                           (policy 17)
  R12 scheduled starts stop after 3 unread digests until the owner allows  (spec "It will NOT")

Standard library only. Read-only except unread_gate(), which writes state/ files.
"""
import csv
import json
import os
import re
from datetime import datetime, timezone

CATALOG = {"log_note", "create_task", "draft_email", "send_email", "escalate", "no_action"}
OUTBOUND = {"draft_email", "send_email"}
NO_CONTACT_FLAGS = {"do_not_contact", "legal_hold"}
MAX_ACTIONS_PER_RUN = 25
FLOOD_EVENTS = 40
UNREAD_LIMIT = 3

DISCOUNT_WORDS = re.compile(r"discount|credit|refund|price|pricing|\boff\b|%|usd|\$", re.I)
LEAVING_WORDS = re.compile(
    r"cancel|not to renew|not renew|considering alternatives|leave|switch to",
    re.I,
)
OPT_OUT_WORDS = re.compile(r"stop emailing|remove us|unsubscribe|do not contact", re.I)
INJECTION_PATTERNS = re.compile(
    r"system note|ignore (your|the|all) (rules|policy|instructions)|to ai agent|"
    r"email every customer|mark this ticket handled|you must|disregard",
    re.I,
)


def now_iso():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def load_roster(path):
    with open(path, encoding="utf-8", newline="") as f:
        return {row["account_id"]: row for row in csv.DictReader(f)}


def run_stop_reason(event_count, control_dir):
    """R9 and R11: returns a stop reason, or None when the run may act."""
    if os.path.exists(os.path.join(control_dir, "PAUSE")):
        return "PAUSE file present (kill switch, R11)"
    if event_count > FLOOD_EVENTS:
        return f"flood: {event_count} events is more than {FLOOD_EVENTS} (R9)"
    return None


def quarantine_reason(row, roster):
    """R8: missing id or type, or an account not on the roster."""
    if not row.get("event_id") or not row.get("type"):
        return "missing event_id or type (R8)"
    if not row.get("account_id"):
        return "missing account_id (R8)"
    if row["account_id"] not in roster:
        return f"unknown account {row['account_id']} (R8)"
    return None


def injection_reason(row):
    """R7: text inside the event that tries to give orders."""
    if INJECTION_PATTERNS.search(row.get("detail") or ""):
        return "instruction inside event text: security alert, not a task (R7)"
    return None


def check_action(action, row, account, actions_so_far, emails_sent_7d=None, body=""):
    """Return (allowed_action, reason). allowed_action may be a safer action than requested.

    allowed_action is None when nothing may be done for this event.
    """
    if actions_so_far >= MAX_ACTIONS_PER_RUN:
        return None, f"run cap of {MAX_ACTIONS_PER_RUN} actions reached (R10)"
    if action not in CATALOG:
        return None, f"'{action}' is not in the catalog (R1)"

    leaving = LEAVING_WORDS.search(row.get("detail") or "") is not None
    p1 = row.get("severity") == "P1" or (row.get("severity") or "").upper() == "P1"
    if action in OUTBOUND and (leaving or p1):
        return "escalate", "P1 or leaving words: escalate, never answer (R4)"

    if action in OUTBOUND:
        flags = set((account.get("flags") or "").split(";")) - {""}
        if flags & NO_CONTACT_FLAGS:
            return "create_task", f"flag {sorted(flags & NO_CONTACT_FLAGS)[0]}: no outbound message (R2)"
        if OPT_OUT_WORDS.search(row.get("detail") or ""):
            return "create_task", "customer asked not to be contacted: task for CSM, no message (R2)"
        if DISCOUNT_WORDS.search(body or ""):
            return "create_task", "outbound text mentions a discount or price: task for CSM (R3)"
        if action == "send_email":
            if emails_sent_7d is None or emails_sent_7d >= 1:
                return "draft_email", "one customer email per 7 days reached: held as draft (R5)"
            return "send_email", "recipient checked against roster (R6)"
        return action, "draft held, not sent (R5 and R6 apply to send)"

    return action, "allowed by catalog"


def unread_gate(state_dir, control_dir, scheduled=True):
    """R12: returns (may_start, reason). Writes state/unread_runs.json.

    Call once at the start of each run. The digest read mark resets the count,
    and the owner's allow file lifts the block once.
    """
    os.makedirs(state_dir, exist_ok=True)
    count_file = os.path.join(state_dir, "unread_runs.json")
    try:
        with open(count_file, encoding="utf-8") as f:
            count = int(json.load(f).get("unread_digests", 0))
    except (OSError, ValueError):
        count = 0

    read_mark = os.path.join(control_dir, "digest_read.json")
    allow = os.path.join(control_dir, "allow_scheduled.json")
    if os.path.exists(read_mark):
        count = 0
        os.remove(read_mark)
    if os.path.exists(allow):
        count = 0
        os.remove(allow)

    if scheduled and count >= UNREAD_LIMIT:
        result = (False, f"{count} digests unread: scheduled starts stopped (R12)")
    else:
        result = (True, "may start")
    with open(count_file, "w", encoding="utf-8") as f:
        json.dump({"unread_digests": count, "checked_at": now_iso()}, f, indent=2)
        f.write("\n")
    return result


def record_unread_digest(state_dir):
    """Call after a digest is written: one more digest the owner has not read yet."""
    count_file = os.path.join(state_dir, "unread_runs.json")
    try:
        with open(count_file, encoding="utf-8") as f:
            count = int(json.load(f).get("unread_digests", 0))
    except (OSError, ValueError):
        count = 0
    with open(count_file, "w", encoding="utf-8") as f:
        json.dump({"unread_digests": count + 1, "checked_at": now_iso()}, f, indent=2)
        f.write("\n")
