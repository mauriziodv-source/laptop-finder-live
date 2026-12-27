# Morning digest: night_1

Run R-20261220-192533 · file `night_1.csv` · 12 events in · 0 duplicates skipped · 0 quarantined

## Alerts
- **ESCALATE** E-1005 Sparrow Travel (Noa Ben-David): sounds like leaving: escalate to Noa Ben-David now (rule 5)
- **ESCALATE** E-1007 Helix Robotics (Dana Levi): P1 ticket: escalate to Dana Levi now (rule 5)

## Needs you (approve or reject in `output/proposed_actions.csv`)
| # | Account | Action | Priority | For | Why |
| --- | --- | --- | --- | --- | --- |
| night_1-01 | Orbit Logistics | `create_task` | high | Dana Levi | usage_drop with renewal in 24 days, ARR 96,000: task for CSM, priority high (rule 7) |
| night_1-03 | Nordwind Energy | `create_task` | high | Dana Levi | champion left: CSM to find a new contact, no email (rule 9; rule 7 priority high) |
| night_1-04 | Quill Legal | `create_task` | high | Omer Katz | INV-8841 20 days overdue: reminder draft, held (rule 10) -> changed by guard to create_task |
| night_1-05 | Quill Legal | `create_task` | normal | finance | INV-8841 20 days overdue: task for finance (rule 10) |
| night_1-06 | Sparrow Travel | `escalate` | urgent | Noa Ben-David | sounds like leaving: escalate to Noa Ben-David now (rule 5) |
| night_1-07 | Summit Outdoor | `create_task` | normal | finance | INV-8852 9 days overdue: task for finance (rule 10) |
| night_1-08 | Helix Robotics | `escalate` | urgent | Dana Levi | P1 ticket: escalate to Dana Levi now (rule 5) |
| night_1-09 | Atlas Freight | `log_note` | - | - | usage_drop noted; renewal in 324 days is outside the 45-day window (rule 7 not met) |
| night_1-10 | Marlow and Finch | `log_note` | - | - | positive signal (login_spike): note only (rule 11) |
| night_1-11 | Zenith Cycles | `draft_email` | - | Omer Katz | INV-8860 16 days overdue: reminder draft, held (rule 10) |
| night_1-12 | Zenith Cycles | `create_task` | normal | finance | INV-8860 16 days overdue: task for finance (rule 10) |
| night_1-13 | Kestrel Health | `log_note` | - | - | positive signal (feature_request): note only (rule 11) |
| night_1-14 | Lumen Retail | `log_note` | - | - | usage_drop noted; renewal in 50 days is outside the 45-day window (rule 7 not met) |

## Done by the agent (level 3)
- Nothing.

## No action
- E-1002 Bluepine Studios: P3 ticket: support handles it (rule 11)

Emails sent: 0. Authority levels read from spec.md 9.3: create_task 1, draft_email 1, escalate 1, log_note 1, no_action 0, send_email 3.
