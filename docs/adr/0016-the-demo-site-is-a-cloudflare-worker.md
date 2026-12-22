# 0016. The demo site is one Cloudflare Worker

## Status
Accepted, 21 Dec 2026.

## Context
The demo needs a free host that asks for no card, and later an address for the chat under the same name as the page, with a limit per visitor and a cap per day.

| Option | For | Against |
|---|---|---|
| Cloudflare Pages | A nicer address, `*.pages.dev` | Cloudflare's own tool now sends new projects to Workers and refused to make one without `--force`. The shared counts we need (Durable Objects) live in a Worker anyway |
| **A Cloudflare Worker with files** | Page and chat in one program, one address, one deploy. Files are free and unlimited | The address holds the account's name |
| Render, free | Runs our Python as it is | Sleeps after 15 minutes and takes about a minute to wake: the first visitor sees nothing. 512 MB of memory |

## Decision
- The Worker is `kazbek`. Its settings are `site/wrangler.jsonc`; the page's rules for browsers are `site/public/_headers`.
- It is published by hand from the Mac with `npm run deploy` ([runbook](../runbooks/deploy-the-site.md)), with a token of its own in `site/.env`.
- Search engines are told to leave it out (`X-Robots-Tag: noindex`) until the site is finished.

## Consequences
- Our Python programs can't run there: the free plan gives a request 10 ms of computing and 128 MB, and the search models need 5 GB. The live chat needs a small version of its own, measured on the same questions.
- Later the same day we found that a Durable Object on the free plan runs for seconds, and runs the chatbot's own Python ([decisions.md](../decisions.md)). So the chat will be a second Worker, `kazbek-chat`, behind this one ([live-chat.md](../specs/live-chat.md)). Only the search models stay behind: Cloudflare hosts the meaning model, but not our reranker. Since 22 Dec 2026 the site has a small Worker of its own, `site/worker.ts`, which serves the files and hands `/api/chatbot/ask` to `kazbek-chat` through a service binding; an ordinary Worker's 10 ms is enough for that.
- The same Cloudflare account holds things this project didn't make. They belong to something else: touch only what this project made.
