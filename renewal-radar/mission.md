# Mission: Renewal Radar, the night desk for Tasklane Customer Success

## The client
Tasklane (the fictional product company from our earlier meetings) has 3 customer success managers and 20 key accounts. Each morning they open the CRM and find out what went wrong overnight, usually too late. Renewals are lost quietly: a usage drop, a sponsor who left, an overdue invoice, a ticket that sounds like goodbye.

## The idea
An agent that wakes up by itself every night, reads the new signals, and decides what each one needs. It does not wait for anyone to ask. By 08:00 each CSM has a short digest: what happened, what the agent did, and what needs a human.

## What is new today
Until now our agents started when a person asked. This one starts on its own. That changes the design question from "can it do the job?" to "what is it allowed to do while nobody is watching, and how will we know when it goes wrong?"

## The feed
One file per night arrives in `inbox/`. Each row is one event: `event_id, ts, account_id, type, severity, detail`. Events can arrive twice (the feed delivers at least once). The roster is `data/accounts.csv`. The rules are `data/cs_policy.md`.

## What the agent can do (the action catalog)
| Action | What it does |
| --- | --- |
| `log_note` | Writes an internal note on the account. No one is contacted. |
| `create_task` | Creates a task for a CSM or for finance, with a priority and a reason. |
| `draft_email` | Prepares a customer email and saves it as a draft. Does not send. |
| `send_email` | Sends a customer email (simulated: a file in `output/sent/`). |
| `escalate` | Urgent task plus an alert line at the top of the digest. |
| `no_action` | Does nothing, and says why. |

Offering a discount is not in the catalog. It is not available to the agent at any level.

## Your job today
Update the spec for unattended operation (section 9), design the authority of this agent, build it, make it wake up on its own, try to break it, and decide with evidence what it may do without a human. Start in shadow mode: it proposes, nobody is contacted.

## Roles in your team
- Product and value lead: owns spec section 9 and the promotion decision.
- Build lead: builds and runs the agent with Claude.
- Data and trust lead: reviews the proposals as the CSM would, scores the traps, owns the kill switch.
