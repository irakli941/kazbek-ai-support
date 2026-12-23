# Publish the live chat, or stop it

Used last: 23 Dec 2026, publishing. A typed question was answered on the published site afterwards.

The live chat is the Cloudflare Worker `kazbek-chat` ([spec](../specs/live-chat.md)). It has no address of its own.

## Publish
Once: `site/.env` and `chatbot/.env` hold their Cloudflare tokens, as in their `.env.example` files.

1. Be on `main`, up to date, with nothing changed.
2. `cd chatbot && uv run python -m chatbot.services.pack_live`. When a help page or a product has changed, it makes the vectors again with a small part of the day's 10,000 free neurons and saves them in `live/vectors.json`: commit that file. Then `uv run python -m chatbot.services.save_answers` asks the site's ready questions again: commit `site/public/saved/answers.json`, and change its date in `site/src/core/words.ts`.
3. `cd live && set -a && . ../../site/.env && set +a && uv run pywrangler deploy`
4. The first time only: add the binding that `site/wrangler.jsonc` names, on a branch, merge it, then publish the site ([deploy-the-site.md](deploy-the-site.md)). Until then the page says the chatbot can't be reached.

## Stop it
Cloudflare dashboard, Workers & Pages, `kazbek-chat`, Settings, delete the Worker. The site's Worker then answers 502, and the page says the chatbot can't be reached. The counts of the limits go with it.

## The free AI allowance
10,000 neurons a day for the whole account, all parts together. Going over blocks every model, and on 22 Dec 2026 the block was still there at 07:28 Tbilisi, three and a half hours after the new day began at 00:00 UTC, while the dashboard said 0 used ([decisions.md](../decisions.md)). So no run of ours may take the account near the 10,000.

## Its spending stop
The chat's models go through the AI Gateway `kazbek-demo` (Cloudflare dashboard, AI, AI Gateway), whose spend limit is the day's cap, and the chat counts its own spend as well ([ai-spend-stop.md](../specs/ai-spend-stop.md)). To change the cap: the gateway's Settings, Spend limits, Edit rule, then **Save** in the bar at the foot of the page (without it nothing changes), and `DOLLARS_A_DAY` in `chatbot/src/chatbot/services/live.py` and in `agent/src/agent/services/host.py`, in one go. The chat's share is $0.30 and the agent's $0.20.

## What it writes to its log
Warnings only: which model failed and why. Never a question or an address.
