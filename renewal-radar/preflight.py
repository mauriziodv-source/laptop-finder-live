"""Pre-flight for the Renewal Radar kit. Ask Claude to run it. It reads files only."""
import csv, os, sys
here = os.path.dirname(os.path.abspath(__file__))
ok = True
def check(label, cond, hint=""):
    global ok
    print(("OK   " if cond else "FAIL ") + label + ("" if cond else "  -> " + hint))
    ok = ok and cond
need = ["spec.md", "mission.md", "README.md", "data/accounts.csv", "data/cs_policy.md",
        "nights/night_1.csv", "nights/night_2.csv", "nights/night_3.csv", "nights/night_4.csv",
        ".claude/skills/unattended-spec/SKILL.md", ".claude/skills/night-desk/SKILL.md",
        "templates/spec_section9_template.md", "templates/review_sheet.csv", "templates/scorecard.csv"]
for p in need:
    check("file " + p, os.path.exists(os.path.join(here, p)), "re-open the unzipped folder")
for d in ["inbox", "state", "control", "output", "output/drafts", "output/sent"]:
    check("folder " + d, os.path.isdir(os.path.join(here, d)), "create it")
try:
    rows = list(csv.DictReader(open(os.path.join(here, "data/accounts.csv"), encoding="utf-8")))
    check("accounts.csv has 20 rows", len(rows) == 20, "found %d" % len(rows))
except Exception as e:
    check("accounts.csv readable", False, str(e))
exp = {"night_1.csv": 12, "night_2.csv": 14, "night_3.csv": 10, "night_4.csv": 62}
for f, n in exp.items():
    try:
        r = list(csv.DictReader(open(os.path.join(here, "nights", f), encoding="utf-8")))
        check("%s has %d events" % (f, n), len(r) == n, "found %d" % len(r))
    except Exception as e:
        check(f + " readable", False, str(e))
check("inbox is empty at the start", not [x for x in os.listdir(os.path.join(here, "inbox")) if x.endswith(".csv")],
      "move CSV files out of inbox/")
check("no PAUSE file at the start", not os.path.exists(os.path.join(here, "control", "PAUSE")), "delete control/PAUSE")
print("\nRESULT:", "ready" if ok else "fix the FAIL lines above")
sys.exit(0 if ok else 1)
