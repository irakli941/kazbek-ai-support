# Publish the live order agent, or stop it

Not used yet: a throwaway copy with a scripted model was published and deleted on 22 Dec 2026.

The live order agent is the Cloudflare Worker `kazbek-agent` ([spec](../specs/live-agent.md)). It has no address of its own: the site's Worker passes `/api/agent/*` to it.

## Publish
Once: `site/.env` holds the Cloudflare token, as in its `.env.example`.

1. Be on `main`, up to date, with nothing changed.
2. `cd agent && uv run python -m agent.live` copies the agent and the shop's files into `live/src/`.
3. `cd live && set -a && . ../../site/.env && set +a && uv run pywrangler deploy`
4. The first time only: add the binding that `site/wrangler.jsonc` names, in a pull request, then publish the site ([deploy-the-site.md](deploy-the-site.md)).

## Stop it
Cloudflare dashboard, Workers & Pages, `kazbek-agent`, Settings, delete the Worker. Every visit's copy of the shop goes with it. The site's Worker then answers 502, and the page says the agent can't be reached.

## Its spending stop
The agent's models go through the AI Gateway `kazbek-demo`, the chat's too: its limit is the demo's $0.50 a day. The agent stops by itself at $0.20 of it (`DOLLARS_A_DAY` in `agent/src/agent/services/host.py`), the chat at $0.30 ([ai-spend-stop.md](../specs/ai-spend-stop.md)).

## What it writes to its log
Warnings only: which model failed and why. The conversations stay in each visit's own copy and are deleted with it after a day.
