# A daily stop on what Cloudflare's AI can cost
Status: tested live (22 Dec 2026: at $0.01 a day the demo's gateway refused the 23rd call, then its cap was set to $0.50, [decisions.md](../decisions.md))

The owner is moving the Cloudflare account to Workers Paid. Then the free 10,000 neurons a day are no longer a wall: more is billed, at $0.011 per 1,000. Cloudflare's own spending limit doesn't cover Workers AI. The owner asked for a hard daily cap in dollars at the gateway, $0.50 a day, for the demo, tested live (22 Dec 2026), and a comparison of models under $3 in all, kept apart from it.

## What it does
1. **Two AI Gateways, both with logs off**, so visitors' questions are stored nowhere:
   - `kazbek-demo`: the live chat's Worker, through `gateway: {id: "kazbek-demo"}` in `env.AI.run`. Spend limit: $0.50 a day, fixed window from 00:00 UTC.
   - `kazbek-dev`: everything on the Mac (the chatbot, `pack_live`, the quality part's gateway, the measuring runs), through the header `cf-aig-gateway-id`, whose value is the setting `CLOUDFLARE_GATEWAY`. On this Mac it is in `chatbot/.env`, the only file with keys, which every run is started with. A second file with a Cloudflare key needs the same line. It is empty for everybody else, because Cloudflare refuses the name of a gateway an account doesn't have. Spend limit: $3 a day, the same window.
2. Past a limit the gateway answers 429 "Spending limit exceeded" (2045 through the binding). The live chat then says "demo limit reached" until 00:00 UTC, the quality part rests every Cloudflare model until then, and the chatbot on the computer says "demo limit reached", because its search needs Cloudflare too.
3. **A second counter in the live chat's own storage.** It adds up what each call cost from the tokens the model reports and the prices in `chat_models.py`, and refuses every question once the day reaches $0.30, its share. The order agent counts the same way and stops at $0.20. A model with no known price counts as the whole day. This one doesn't depend on the gateway.
4. A test in each part holds that its Cloudflare calls name their gateway.

## What it doesn't cover
- Calls that name no gateway: a part started without `CLOUDFLARE_GATEWAY`, the dashboard's playground, a script, another project on the account.
- The gateway "can be exceeded slightly" by calls already in flight, and lets calls through when it can't read the spend. The second counter covers both for the demo; the Mac's runs rely on the gateway and on each run saying its cost beforehand.
- Whether the gateway knows the price of `@cf/` models is not documented: the test with $0.01 settles it.

## When Cloudflare is down
- **Only Cloudflare's AI is down** (or the day's cap is reached): the site loads as usual. The mountain, the three stops with their saved answers, and Replay all work, since none of them asks a model. A typed question gets "no model could answer right now" with "Try again" (or "Demo limit reached" with the time it opens again), and the order agent says the same.
- **All of Cloudflare is down:** the site itself is served by Cloudflare, so the visitor's browser shows its own "can't reach this site" error. There is no page to show a message on, and nothing we can do about it from inside the site.

## The order the models are asked in
The chat: Inkling 2 Small, DeepSeek V4.1 Flash, Gemma 4 26B. The order agent: DeepSeek, Inkling, Gemma. Both from the model comparison of 22 Dec 2026 ([decisions.md](../decisions.md)). It is one list in each part, because the parts share no code (ADR 0008): `MODELS` in `chatbot/src/chatbot/services/live.py` and in `agent/src/agent/services/host.py`. Changing the order is those two lists, plus a price in `PRICES` beside each for a new model.

## Done when
With the demo's cap at $0.01, a few questions on the live chat are answered and then refused with "demo limit reached", and the gateway's page shows the spend. Then the cap is set to $0.50. Written down with the date.
