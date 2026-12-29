---
name: preflight
description: Check that this laptop, repo, accounts and Claude connections are ready to take an orchestration live (GitHub, Render, n8n, API key handling). Use when the student says "preflight", "am I ready to go live", or before running /go-live.
---

# Preflight: are we ready to go live?

Run every check, report a table (check / result / what to do), and stop for the student on each FAIL. Never ask the student to paste a key, token or password into this chat. If a check needs a secret, tell them to put it in `app/.env` or in the service's dashboard themselves (README, "Where each secret goes").

## A. This folder (you can check these yourself)
1. Git: `git rev-parse --is-inside-work-tree`, and `git remote -v` shows a GitHub remote that belongs to the STUDENT, not the instructor. Then `git fetch origin` and `git status -sb`: branch is `main`, it tracks `origin/main`, and nothing is left to push. FAIL = not a repo, no remote, someone else's remote, or `main` not pushed. Point to README, "Before class: your project is on GitHub".
2. `.gitignore` lists `.env` and `.mcp.json`; `git ls-files` shows neither tracked. FAIL if a secret file is tracked (tell them to stop and ask the instructor; do NOT print the file).
3. `app/.env.example` exists; `app/.env` exists locally (do not read its values; only confirm the names in `.env.example` all appear as names in `.env`).
4. `python -m pytest -q app/tests` passes.
5. `render.yaml` and `.github/workflows` are in the top folder of the repo, and its service name is not the default `my-desk` (names must be unique on Render).
6. No Claude login in the live path: search `app/` and everything `app/desk.py` imports for code that starts the `claude` command or selects a `claude-code` engine. FAIL if found: once hosted, only mock data or the API key works. (Using Claude Code to BUILD the project is fine.)
7. Repo visibility: ask whether the repo is public or private. Public = WARN, not FAIL: anyone can read the nightly run's log. Fine with made-up lab data; note it in PAINPOINTS row 8.
8. Dashboard: look for the student's own screens (HTML pages, a local web server they open in a browser, a console folder). Report "Dashboard found: <where>" or "No dashboard of your own: the kit's dashboard will be used". Never skip this line. Check that `app/console.py` and `app/online/` exist.
9. Sign-in names: `DASH_EMAIL` and `DASH_PASSWORD` appear as NAMES in `app/.env` (do not read the values). WARN if missing: the live address would show "Sign-in is not set up".
10. Live check on the laptop: if the app is running locally, run `python tools/live_check.py http://localhost:8000`. It must say ALL PASSED before anything goes live.

## B. Claude connections (check what tools you actually have; do not guess)
For each, look at the tools available to you in this session, then try ONE harmless read call. "Connected" in a list is not enough: a connector can show connected and load zero tools.

| Need | Look for | Harmless read to try | If missing |
|---|---|---|---|
| GitHub | tools named like `github` / list repos, issues | list the student's repos (or get the current repo) | Claude Desktop: Settings > Connectors > GitHub, approve the code it shows. Claude Code: see README section "Connect GitHub". The `gh` CLI is an acceptable substitute: `gh auth status`. |
| Render | tools named like `render` / list services | list workspaces | Claude Code: `/plugin install render@claude-plugins-official`, restart, approve in the browser on first use. Or skip: the student clicks in the Render dashboard (the lab works either way). |
| n8n (after the trial starts) | tools named like `n8n` / search workflows | search workflows | In n8n: Settings > Instance-level MCP > Enable; open the workflow > mark it "Available in MCP"; copy the Server URL (ends `/mcp-server/http`); add it as a connector. Reconnect if it shows Connected but lists no tools. |

Rule for Render: connecting it is OPTIONAL and the student decides. If connected, it can create and deploy services and change environment variables in their workspace. The student types secret values into Render's dashboard by hand either way.

## C. Accounts and email (ask the student; you cannot verify these)
Ask: "Which email account will send your results, and who receives them?" WARN if it is a work or main mailbox; recommend a test Gmail account, sending only to themselves. Remind them of `templates/LOGINS.md`: this app gets its own logins, named with its name, and never shares a login with another app.
Ask yes/no for each and record it: GitHub account with the repo pushed; Render account (signed in with GitHub; Render may ask for a card for a $1 verification that is reversed, which is a student decision; if they refuse, use the no-card fallback in the README); a NEW Claude API key created for this app with its own workspace and a spend cap (not the Meeting 5 key, not the instructor's); n8n trial: signed up already, or not yet (both are fine: the trial clock starts at sign-up, so later is better; in class we sign up and connect it to Claude together). If n8n tools already load in section B, the student skips the n8n sign-up and connection steps.

## D. Report
Print the table. Then one line: READY / NOT READY and the single next action. Write the result (names and PASS/FAIL only, no values) to `NEEDS.md` under "Preflight".
