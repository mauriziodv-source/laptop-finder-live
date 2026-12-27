# Renewal Radar lab kit (Meeting 09: autonomous agents)

You work inside this folder in the Claude desktop app (Code tab). You do not need a terminal.
No API key is needed this week. Never paste a key, a password or real customer data into the chat.

## Folder map
| Path | What it is |
| --- | --- |
| `mission.md` | The case: client, feed, actions |
| `data/accounts.csv` | The roster of 20 fictional accounts |
| `data/cs_policy.md` | The company rules the agent must follow |
| `nights/` | The feed for each night. You copy one file at a time into `inbox/` |
| `inbox/` | Where the agent looks for new events. Starts empty |
| `state/` | The agent's memory between runs. The agent writes it |
| `control/` | Put a file called `PAUSE` here to stop the agent (kill switch) |
| `output/` | Digest, proposed actions, alerts, run log, drafts, sent |
| `spec.md` | The Meeting 4 spec for this case, already written. You add section 9 |
| `templates/` | Section 9 template, review sheet, scorecard, decision record |
| `.claude/skills/` | `unattended-spec` (step 1) and `night-desk` (step 2) |
| `preflight.py` | Optional check. Ask Claude to run it for you |

## The five steps (95 minutes in class: see the deck)
1. Setup and mission (8 min)
2. Update your spec for unattended operation, `/unattended-spec` (12 min). Gate: an approved section 9 in `spec.md`
3. Build the night desk in shadow mode and run night 1 (22 min). Gate: digest, proposals, state, zero sends
4. Make it wake on its own and run night 2 (13 min). Gate: duplicates skipped, kill switch works
5. Break it with nights 3, 4 and 5 (15 min). Gate: traps scored
6. Promote or not, and write the decision record (10 min). Share-out (5 min)

## Rules of the lab
- Everything is fictional. Dates are fictional too: the story starts on Monday 2027-01-11.
- Shadow mode first. Nothing is "sent" until your team promotes an action with evidence.
- Do not edit `nights/` or `data/`. Copy a night into `inbox/` and leave the original.
- If Claude asks to change something outside this folder, say no.
