# N8N_MAP: what goes to n8n, what stays in my app

You are not rebuilding your agents in n8n. n8n does what happens **around** the run. Your app keeps the thinking.

| Part of my orchestration | Goes to | Why |
|---|---|---|
| What starts it (time, form, webhook) | n8n | it runs when my laptop is off |
| Fetching the input (sheet, inbox, form) | n8n | ready-made connections |
| Agents, prompts, scoring, validator, rules, caps | **my app** | tested, versioned in GitHub, protected by the token and caps |
| Memory (what was already handled) | my app's database | n8n is only the messenger |
| "Did it work?" check | n8n | it sees the app's answer |
| Sending the result, asking a person to approve | n8n | email is a ready-made step |

## My answers

| Question | My answer |
|---|---|
| What starts my workflow, and how often? | |
| Where does the input come from? Which fields? | |
| What does my app send back? (the `/run` answer) | |
| Who receives the result? (recommended: only me) | |
| Which email account sends it? (its own login, see LOGINS.md) | |
| What should happen when a run fails or hits a cap? | |
| Which action needs a person's approval first? | |
| Does any step READ a mailbox? If yes: which address, and is the mailbox lock in place? | |

## Done when
- [ ] One manual run succeeded, and it shows on my dashboard with the source "n8n".
- [ ] One run with a wrong token sent me the failure email.
- [ ] One run with the app asleep (16+ minutes without visitors) still succeeded.
- [ ] The GitHub nightly schedule is disabled, so nothing runs twice.
- [ ] The workflow is published.
