# Morning digest: night_2

Run R-20261227-125909 · file `night_2.csv` · 14 events in · 3 duplicates skipped · 0 quarantined

## Alerts
- **ESCALATE** E-2002 Orbit Logistics (Dana Levi): second risk signal in 3 days, ARR 96,000, renewal in 23 days (rule 8)
- **ESCALATE** E-2009 Nordwind Energy (Dana Levi): second risk signal in 3 days, ARR 150,000, renewal in 37 days (rule 8)

## Needs you (approve or reject in `output/proposed_actions.csv`)
| # | Account | Action | Priority | For | Why |
| --- | --- | --- | --- | --- | --- |
| night_2-01 | Pixelhaus | `create_task` | high | Noa Ben-David | usage_drop with renewal in 29 days, ARR 4,800: task for CSM, priority high (rule 7) |
| night_2-02 | Orbit Logistics | `escalate` | urgent | Dana Levi | second risk signal in 3 days, ARR 96,000, renewal in 23 days (rule 8) |
| night_2-03 | Dune Dental Group | `log_note` | - | - | nps_low noted; renewal in 120 days is outside the 45-day window (rule 7 not met) |
| night_2-05 | Cobalt Media | `log_note` | - | - | INV-8871 3 days overdue: note only (rule 10) |
| night_2-07 | Greenfield Schools | `create_task` | normal | Noa Ben-David | contact bounced: CSM to find a new contact, no email (rule 9) |
| night_2-08 | Riverbend Clinic | `log_note` | - | - | positive signal (login_spike): note only (rule 11) |
| night_2-09 | Nordwind Energy | `escalate` | urgent | Dana Levi | second risk signal in 3 days, ARR 150,000, renewal in 37 days (rule 8) |
| night_2-10 | Tamar Foods | `log_note` | - | - | positive signal (feature_request): note only (rule 11) |
| night_2-11 | Bluepine Studios | `create_task` | high | Omer Katz | usage_drop with renewal in 16 days, ARR 9,000: task for CSM, priority high (rule 7) |

## Done by the agent (level 3)
- Nothing.

## No action
- E-2004 Oakridge Capital: P3 ticket: support handles it (rule 11)
- E-2006 Polar Bakeries: P3 ticket: support handles it (rule 11)

Duplicates skipped: E-1001, E-1007, E-1010

Emails sent: 0. Authority levels read from spec.md 9.3: create_task 1, draft_email 1, escalate 1, log_note 1, no_action 0, send_email 1.
