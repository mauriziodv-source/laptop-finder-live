# PAINPOINTS: what can go wrong, and what we did about it

| # | Area | Risk for THIS orchestration | How it would show | Guard | Test | Status (Guarded / Accepted for now / Open) |
|---|---|---|---|---|---|---|
| 1 | Credentials | | | | | |
| 2 | CRM / external systems | | | | | |
| 3 | Security (public URL) | | | | | |
| 4 | Memory and state | | | | | |
| 5 | Performance | | | | | |
| 6 | Scale and cost | | | | | |
| 7 | Observability | | | | | |
| 8 | Public results (who can read logs, `/status`, the repo?) | | | | | |
| 9 | Dashboard online (sign-in, dead buttons, laptop-only features) | | | | | |
| 10 | Email (wrong person, wrong sending account, silent failure) | | | | | |
| 11 | Shared logins (one login used by two apps or workflows) | | | | | |
| 12 | Two timers (GitHub and n8n both run the same job) | | | | | |
| 13 | Sleeping app (the nightly call arrives while the free host sleeps) | | | | | |

Rule: Accepted and Open are fine. Unwritten is not.
