# Go-Live Kit (Meeting 10) · v4

Goal by the end of the lab: you open **your own address on your phone, sign in, and see your dashboard**, running outside Claude and outside your laptop, deployed from **your GitHub repo**. Five tabs prove it: **your dashboard**, the Render service page, the GitHub Actions run, the Console usage page, and (after the n8n step) n8n's Executions page.

"Deployed" only counts when the live check passes and you have pressed **Run now** on your phone and seen the result.

## What is in here
| Path | What it is |
|---|---|
| `.claude/skills/preflight` | "am I ready?" check: repo, secrets hygiene, tests, Claude connections |
| `.claude/skills/go-live` | the prompt target: say **make this orchestration operational** |
| `app/` | small web service: `/healthz`, `/status`, `/run` (token, rate limit, daily caps, pause) + tests |
| `app/desk.py` | the ONE file you change: your orchestration as `run_once` |
| `app/console.py`, `app/online/` | your dashboard at `/`, behind a sign-in page; its Run button uses the same limits as `/run` |
| `render.yaml` | Render Blueprint (free web service) |
| `.github/workflows` | `checks.yml` tests on every PR; `nightly.yml` free scheduler |
| `tools/live_check.py` | the SAME test set for your laptop and your live address |
| `tools/stress.py` | 50-request stress test against your live URL |
| `templates/` | NEEDS, PAINPOINTS, SECRETS, LOGINS (one login per app), N8N_MAP, `n8n-workflow.json` (ready to import) |

## Before you start: what it costs and what can go wrong
- **Money.** The only required payment is Claude API credit ($5 minimum, prepaid). GitHub, Render's free plan and the n8n trial cost nothing. With a card on file, Render can bill extra bandwidth or build minutes. n8n after the trial: Starter, $24 a month, or $20 a month billed yearly (checked 17 Dec 2026).
- **Set a spend limit on your API key** in the Claude Console. It is the only limit that always holds: the app's own caps reset when the free host sleeps.
- **Public repo = public nightly log.** Fine for the lab's made-up data, never for real customers.
- **Free hosts sleep and forget.** After 15 idle minutes the app sleeps (about a minute to wake) and everything it remembered is erased. Real memory needs a database.
- **Email.** Send from a **test** Gmail account, only to yourself. Never from your work mailbox.
- **One app = its own logins.** Read `templates/LOGINS.md` before you create any login in n8n. Sharing a login between two apps caused a real incident while this kit was tested.
- **Shadow mode stays on.** The agents only propose; nothing is sent, bought or changed for real.
- **Plan the time.** Putting the reference app live, with every glitch included, took 1 h 42 min, of which Claude worked about 23 minutes. Most of the time went to accounts, secrets, sign-ins and waiting for deploys. Do the "Before class" steps at home.

## Before class: your project is on GitHub
Render deploys from GitHub, so this must be done first. Do it BEFORE copying the kit in, so your own version is safe.
1. On github.com: **+** > **New repository**. Give it a name, choose Private or Public, and leave "Add a README", .gitignore and license OFF. Create it and copy its URL.
2. In your project folder, make sure a `.gitignore` file exists and contains the lines `.env` and `.mcp.json`.
3. In a terminal in your project folder (skip `git init` if it is already a git repo):
```
git init
git add -A
git status
```
**Stop and read the list.** If `.env` or any file with a key is in it, do not continue: run `git rm --cached <file>`, add it to `.gitignore`, and check again.
```
git commit -m "My orchestration before go-live"
git branch -M main
git remote add origin <your repo URL>
git push -u origin main
```
4. Done when: you refresh the repo page on github.com, see your files on `main`, and do NOT see `.env`.

If git says `origin` already exists, run `git remote -v`. If it points to the instructor's repo, change it to yours: `git remote set-url origin <your repo URL>`.

## Copying the kit in
The kit goes in the top folder of your repo (GitHub only runs workflows from there). **Do not overwrite your own files.** Your project may already have a `README.md`, a `.gitignore` or an `app` folder with its own `server.py`. Unzip the kit somewhere else and tell Claude:

> Copy the go-live kit from <folder> into this project. Do not overwrite any file of mine. Merge .gitignore, save the kit's README as GO-LIVE.md, and if I already have an app folder, put the kit's app in a folder called service and update render.yaml, the checks workflow and the two kit skills to match.

## The three words that matter
1. Open your project folder in Claude Code with the kit copied in, say: **/preflight**.
2. When it says READY, say: **make this orchestration operational**.
3. Claude asks questions, writes NEEDS.md and PAINPOINTS.md, you approve, then it builds. You click and paste secrets; Claude does the rest.

## Security rules (non-negotiable)
- Secret VALUES go only in your local `.env` and in the Render / GitHub dashboards, typed by you. Never in a chat with Claude, never in a screenshot, never on the shared screen.
- Use a NEW Claude API key for this app, in its own Console workspace, with a spend cap you can afford to lose. This is the only cap that always holds: the app's daily caps and its pause switch reset when the free host sleeps or restarts.
- **Check who can read your results.** In a public repo, the nightly run's log is public. That is fine for this lab's made-up data, so carry on. For any real system: private repo, or do not print results to logs.
- Your URL can spend your money. `RUN_TOKEN` + rate limit + daily caps + `SHADOW=1` are what stop a stranger. Keep them.

## Accounts (do before class, about 30 minutes)
1. **GitHub** (free). Private repos are free. Then do "Before class: your project is on GitHub" above.
2. **Render** (https://render.com): "Sign in with GitHub". Render sometimes asks for a card for a $1 verification that is reversed. This is your call. No card? Use the fallback below.
3. **Claude Console**: create a new workspace and key with a cap. API use is prepaid ($5 minimum) and separate from your Claude login. No key? Mock mode still works.
4. **A test Gmail account** for the app's emails (not your work or main mailbox).
5. **n8n: sign up as late as you can** (Saturday evening at the earliest), or in class. The 14-day trial starts at sign-up and the instance is deleted when it ends. Already signed up? That's fine, keep it.

## Two ways to run, and only two
| Mode | When | Cost |
|---|---|---|
| **Mock data** | `ANTHROPIC_API_KEY` is empty | free |
| **Live** | `ANTHROPIC_API_KEY` is set | your API credit |

Your lab may also have run on your laptop's Claude login (the `claude` command). That login does not exist on a host, so leave that path out of the live version. You still use Claude Code to build.

## Where each secret goes
Your laptop's `.env` never travels to GitHub or Render. You type each value once in every place that needs it, yourself, off the shared screen.

| Name | What it is | Type it in |
|---|---|---|
| `ANTHROPIC_API_KEY` | lets the app call Claude | Render |
| `RUN_TOKEN` | a long password you invent; whoever has it can run your app | Render **and** GitHub (and the n8n credential) |
| `DASH_EMAIL` | the email you sign in with on your dashboard | Render (and `app/.env` for local tests) |
| `DASH_PASSWORD` | a long password for the dashboard; with an API key it guards real money | Render (and `app/.env` for local tests) |
| `DESK_URL` | your live address | GitHub |
| `LANGSMITH_API_KEY` and any other service key | only if your own code uses that service; the kit's app does not | Render |

**Render, first deploy:** New > Blueprint > pick your repo. Repo not in the list? Click **Configure GitHub** (or Configure account) and give Render access to **that repo only**. Render asks for `RUN_TOKEN`, `ANTHROPIC_API_KEY`, `DASH_EMAIL` and `DASH_PASSWORD` in the form.
**Did my push deploy?** Render does not always deploy by itself after a push. After each push, open the service page and check that the commit shown is your latest. If it is older: **Manual Deploy > Deploy latest commit** (about 1 minute).
**Render, later (add or change a key):** Dashboard > your service > **Environment** > under Environment Variables click **Edit** (if shown) > **Add variable** > Key and Value > **Save and deploy**. "Save only" does not update the running app.
**Many keys at once:** in the same place, the Add variable menu has **Import from .env**. Check the list before saving: `APP_ENV` should be `prod`, and `RUN_TOKEN` must not be `local`.
**GitHub:** your repo > **Settings** > **Secrets and variables** > **Actions** > **New repository secret**.
**Your laptop (local tests only):** `app/.env`.

Leaked a key, even for a second? Delete it where you created it, make a new one, and update the places above.

## What "free" really means on Render
- A free web service **goes to sleep after 15 idle minutes** and takes about a minute to wake.
- Its **disk is erased** on restart, redeploy and spin-down. Anything your orchestration "remembers" in a file or in memory is gone. You will watch this happen in the lab (`/status` > `remembered`). The fix is a database; that is the stretch goal.
- There is no free cron on Render. Your nightly trigger is a GitHub Actions schedule.
- In a **public** repo, GitHub switches a schedule off after 60 days without repository activity. Do not count on the nightly run itself as activity. Push a commit now and then, or re-enable it: Actions > nightly-run > **Enable workflow**.

## Your dashboard online
Your live address opens a **sign-in page**, then your **dashboard**: the last runs and their results, what waits for you, runs and tokens used today, a **Run now** button and a **Pause** switch. It says **Demo data** or **Live**, and **Shadow mode**, at the top.

- **Who can sign in:** only `DASH_EMAIL` + `DASH_PASSWORD` from Render's Environment page. Not set = nobody can sign in.
- **Run now** uses the same limits as `/run`. **Pause** stops n8n and GitHub runs too.
- **Your own screens:** during `/go-live`, Claude lists every screen you have locally and which ones will work online, and you approve the list before it builds. Anything that needs your laptop (Claude login, local files, `localhost` links) is switched off and labelled **Only on your computer**.
- **Asleep:** the page says it is waking up and tries again by itself. After a sleep, the run list starts from zero (the memory lesson).

## Check it like a user: the live check
The same test set runs against your laptop and your live address, so "it worked on my laptop" and "it works live" mean the same thing.
```
python tools/live_check.py http://localhost:8000
python tools/live_check.py https://<your-service>.onrender.com
```
Without any values it checks like a stranger: the app wakes, the address opens a sign-in page, no data and no run without signing in, `/run` refuses a missing or wrong token. To also check the sign-in and start one run, set the values **in that terminal** (never in a chat, never on the command line), then add `--run`:
```
$env:DASH_EMAIL = Read-Host "email"; $env:DASH_PASSWORD = Read-Host "password"; $env:RUN_TOKEN = Read-Host "RUN_TOKEN"
python tools/live_check.py https://<your-service>.onrender.com --run
```
`--run` is free in mock mode; with an API key it costs one run. Done when it says **ALL PASSED** for both addresses, and you did the manual checks it prints (phone, Run now, labels).

## Connect GitHub to Claude (pick one)
- **Claude Desktop:** Settings > Connectors > GitHub. A code appears; approve it on github.com.
- **Claude Code:** the simplest is the `gh` CLI (`gh auth login`). For the MCP server with a personal access token: set it as `GITHUB_PAT` in your terminal (the command does not read `.env`), then, on Mac/Linux, `claude mcp add --transport http github https://api.githubcopilot.com/mcp/ --header "Authorization: Bearer $GITHUB_PAT"`. Check with `claude mcp list`.

## Connect Render to Claude (optional)
Claude Code: `/plugin install render@claude-plugins-official`, restart, and approve in the browser the first time. Render's server can create and deploy services and edit environment variables; it cannot delete services. If you prefer, skip it and click in the dashboard. You type secret values yourself either way.

**No-card fallback:** run the app on your laptop (see "Run the tests and the app locally") and show the live URL from the instructor's demo service. You still finish GitHub, tests, caps and the stress test locally.

## The n8n step (14-day trial, together in class)
**0. Sign up and connect n8n to Claude (we do this together).** Skip whatever you already have:
| Where you are | What to do |
|---|---|
| No n8n account yet | Sign up at https://app.n8n.cloud/register (14-day trial, no card). Write down your instance address. |
| Account, not connected to Claude | In n8n: Settings > Instance-level MCP > **Enable MCP access**. Copy the Server URL (ends `/mcp-server/http`) and add it to Claude as a connector (OAuth). |
| Already connected | Run `/preflight`. If it shows n8n tools **actually loading** (not just "Connected"), skip to step 1. |

You are not rebuilding your agents in n8n. n8n does what happens **around** the run (the timer, the input, the "did it work?" check, the emails). Your app keeps the thinking. Fill in `templates/N8N_MAP.md` first.

**1. Logins first** (read `templates/LOGINS.md`). In n8n > Credentials, create two NEW logins for this app only, named with its name:
- `MYAPP · run token`: type **Header Auth**, name `X-Run-Token`, value = your RUN_TOKEN (you type it).
- `MYAPP · Gmail · test-account`: type **Gmail OAuth2 API** > Sign in with Google > your test account.
Never pick a login that belongs to another app, and never use Switch account on one.

**2. Import the workflow.** New workflow > three-dot menu > **Import from File** > `templates/n8n-workflow.json`. It does: every night 03:00 > wake the app > wait 60 s > check it is awake (5 tries) > run > did it work? > email the digest, or email an alert.
- Replace `YOUR-APP` in the three web steps and `YOUR-OWN-EMAIL` in the two email steps.
- To let Claude see and run it: open the workflow's settings > **Available in MCP**. All connected clients see every workflow you enable, so enable only this one.
- "Run my orchestration": choose `MYAPP · run token`. Both email steps: choose `MYAPP · Gmail · test-account`.
- Never switch on retries for "Run my orchestration": each retry is a full, possibly paid, run.

**3. Test three times before you publish:**
| Test | How | Done when |
|---|---|---|
| Normal run | Execute workflow | the digest email arrives, and your dashboard shows a run from "n8n" |
| Failure | put a wrong token in a COPY of the workflow, run it | the alert email arrives with status 401 |
| Asleep | no visitors for 16+ minutes, then run | it still succeeds (the wait step does its job) |

**4. Publish, then switch off the GitHub nightly schedule** (Actions > nightly-run > Disable workflow), or everything runs twice.

**Know the limits:**
- n8n's green "Account connected" is not proof. Only a real email proves the Gmail login works.
- The alert email uses the same Gmail login, so it cannot report a Gmail failure. **No email in the morning = something is wrong:** check n8n's Executions page.
- The trial stops any run after **180 seconds**. A slow orchestration must answer quickly.
- An exported workflow contains login names and your email address. Read it before pushing it to GitHub.
- After the course: Google account > Security > Third-party access > remove n8n.

**Check the connection:** ask Claude "list my n8n workflows and tell me when the last one ran".

## Run the tests and the app locally
From the project folder, in PowerShell:
```
python -m pip install -r app/requirements.txt pytest
python -m pytest -q app/tests
Copy-Item app/.env.example app/.env
```
Open `app/.env`, set `RUN_TOKEN=local`, put any email and password in `DASH_EMAIL` and `DASH_PASSWORD`, leave `ANTHROPIC_API_KEY` empty, save. Then:
```
python app/server.py
```
Open http://localhost:8000 in your browser and sign in. In a second terminal:
```
curl.exe -s -X POST -H "X-Run-Token: local" http://localhost:8000/run
python tools/live_check.py http://localhost:8000
```
Mac/Linux: use `cp` instead of `Copy-Item` and `curl` instead of `curl.exe`.

It runs in **mock mode** (costs nothing) until `ANTHROPIC_API_KEY` is set. With a key in `app/.env`, local runs cost money too.

## Stretch goals
- Keep memory in a free database so duplicates stay suppressed across restarts (note: Render's free Postgres expires after 30 days; other free tiers exist).
- Move PRs to a "red check blocks merge" rule (needs a plan that supports branch protection on private repos, or a public repo).
- Raise autonomy from shadow to level 1 only after you have reviewed enough samples.
