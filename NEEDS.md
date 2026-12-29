# NEEDS: what Laptop Finder needs to run on its own

Orchestration: Laptop Finder (option A: search on laptop, check and rank online)   Owner: Maurizio   Date: 29 Dec 2026

## How it works online (option A)
1. **On your laptop (unchanged):** Claude searches Zap, KSP, Ivory and Bug and writes `results.json`. You commit and push it.
2. **Online, every Sunday 09:00 or Run now:** the app reads the latest `results.json` from the repo (`RESULTS_URL`, the public raw GitHub address; no secret). It re-checks H1 to H6 in code, sends the top 10 plus "unverified" laptops to the verifier (a Claude API call in Live mode, a rule check in Demo mode), flags new models and price changes against the last run, and writes the digest shown on the dashboard.
3. Nothing is bought, signed in to or contacted. Shadow mode stays ON.

## Accounts
| Service | Why | Free or paid | Card? | Created by me |
|---|---|---|---|---|
| GitHub | code home, tests, `results.json` hand-off, weekly trigger | free | no | [x] |
| Render | hosts the URL (laptop-finder-mau.onrender.com) | free web service | maybe ($1 verify, reversed) | [x] |
| Claude Console | verifier calls (Live mode) | prepaid, I set a cap | yes | [x] |
| n8n | weekly timer + digest email (trial) | 14-day trial | no | [ ] check |

## Keys and tokens (NAMES only. Never values.)
| Name | Owner | Scope | Cap | Expires | Lives in |
|---|---|---|---|---|---|
| ANTHROPIC_API_KEY | me | this app only, own Console workspace | $1.0 | ____ | Render env (+ local .env only if I want paid local runs) |
| RUN_TOKEN | me | who may call /run | n/a | rotate monthly | Render env + GitHub secret + n8n credential |
| DASH_EMAIL / DASH_PASSWORD | me | who may open the dashboard | n/a | change if shared | Render env + local .env |
| DESK_URL | me | weekly workflow | n/a | n/a | GitHub secret |
| RESULTS_URL | me | where the app reads results.json (public, not secret) | n/a | n/a | render.yaml |
| `LAPTOP-FINDER · run token` (n8n Header Auth) | me | n8n calls /run | n/a | with RUN_TOKEN | n8n credential |
| `LAPTOP-FINDER · Gmail · maurizio1dvai` | me | n8n sends my digest | n/a | end of trial, remove by hand | n8n credential (this app only) |

## Data access (sandbox first)
| System | What it reads/writes | Least privilege | Sandbox ready |
|---|---|---|---|
| Israeli store pages | read, ON THE LAPTOP ONLY | public pages, no login, reject cookies | yes |
| GitHub `results.json` | the app reads it | public raw file, read-only, no token | yes |
| App memory (seen models, last prices) | app writes | in-process; erased on sleep (PAINPOINTS 4) | yes |
| Gmail maurizio1dvai@gmail.com | n8n sends, never reads | send only, to myself | [ ] |

## Trigger and output
Trigger: weekly, Sunday 09:00 Israel (GitHub Actions now, n8n later; never both) + Run now on the dashboard
Output goes to: dashboard (signed in) + weekly digest email   Autonomy level (0-4): 1 (suggest)   Shadow mode: ON
Email sent from: maurizio1dvai@gmail.com (separate AI account)  Sent to: maurizio1dvai@gmail.com (only me)

## Dashboard online (what I will see at my live address)
| Screen or button | Works online? | If not, why (label it "Only on your computer") |
|---|---|---|
| Ranked cards and table, scores, badges, Excluded section | yes, behind sign-in | |
| Filters, weights, Reset all filters, Reset weights, Clear selection | yes (in the browser) | |
| Load pasted JSON | yes | |
| Run now (new) | yes, same limits as /run | |
| Pause agent | yes, rewired to the app's own Pause | was the laptop helper at 127.0.0.1:8765 |
| Mark digest read | yes | |
| Demo data / Live + Shadow mode labels | yes, always visible | |
| Allow scheduled starts (control/schedule.json) | no | Only on your computer: online schedule lives in GitHub / n8n |
| Web search of the stores | no | Only on your computer (option A) |

## Claude connections (run /preflight)
| Connection | Needed | Tools load? |
|---|---|---|
| GitHub | optional (I push by hand) | [ ] not connected |
| Render | optional (I click) | [ ] not connected |
| n8n | trial step | [x] |

## Preflight result
### Preflight 29 Dec 2026: READY
| Check | Result |
|---|---|
| Git repo, own remote, main pushed | PASS |
| .env / .mcp.json not tracked | PASS |
| app/.env has all names from .env.example | PASS |
| Tests (34) | PASS |
| render.yaml + workflows at top, unique name (laptop-finder-mau) | PASS |
| No Claude login in live path | PASS |
| Repo visibility | WARN: public (nightly log, results.json, spec.md readable by anyone; PAINPOINTS row 8) |
| Dashboard | Found: control_panel.html, app/index.html (own screens); kit dashboard in app/online/ |
| DASH_EMAIL / DASH_PASSWORD names in app/.env | PASS |
| Live check http://localhost:8000 --run | ALL PASSED (11/11) |
| GitHub connection in Claude | Missing (optional; student pushes by hand) |
| Render connection in Claude | Missing (optional; click path) |
| n8n connection in Claude | PASS (tools load) |
| Sending email | maurizio1dvai@gmail.com (separate AI account, not work mailbox) |
| Render account | yes |
| New Claude API key with own workspace + cap | yes |
