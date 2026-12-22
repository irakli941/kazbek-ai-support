# A daily stop on what Cloudflare's AI can cost
Status: building (the gateways exist since 22 Dec 2026, and our code sends every Cloudflare call through one. Left: proving the demo's stop with its test cap of $0.01 once Cloudflare answers again, then setting it to $0.50)

The owner is moving the Cloudflare account to Workers Paid. Then the free 10,000 neurons a day are no longer a wall: more is billed, at $0.011 per 1,000. Cloudflare's own spending limit doesn't cover Workers AI. The owner asked for a hard daily cap in dollars at the gateway, $0.50 a day, for the demo, tested live (22 Dec 2026), and a comparison of models under $3 in all, kept apart from it.

## What it does
1. **Two AI Gateways, both with logs off**, so visitors' questions are stored nowhere:
   - `kazbek-demo`: the live chat's Worker, through `gateway: {id: "kazbek-demo"}` in `env.AI.run`. Spend limit: $0.50 a day, fixed window from 00:00 UTC. Set to $0.01 until the stop is proven.
   - `kazbek-dev`: everything on the Mac (the chatbot, `pack_live`, the quality part's gateway, the measuring runs), through the header `cf-aig-gateway-id: kazbek-dev`. Spend limit: $3 a day, the same window.
2. Past a limit the gateway answers 429 "Spending limit exceeded" (2045 through the binding). The live chat then says "demo limit reached" until 00:00 UTC, the quality part rests every Cloudflare model until then, and the chatbot falls back to the next model.
3. **A second counter in the live chat's own storage.** It adds up what each call cost from the tokens the model reports and the prices in `chat_models.py`, and refuses every question once the day reaches $0.50. A model with no known price counts as the whole day. This one doesn't depend on the gateway.
4. A test in each part holds that its Cloudflare calls name their gateway.

## What it doesn't cover
- Calls that name no gateway: the dashboard's playground, a script, another project on the account.
- The gateway "can be exceeded slightly" by calls already in flight, and lets calls through when it can't read the spend. The second counter covers both for the demo; the Mac's runs rely on the gateway and on each run saying its cost beforehand.
- Whether the gateway knows the price of `@cf/` models is not documented: the test with $0.01 settles it.

## When Cloudflare is down
- **Only Cloudflare's AI is down** (or the day's cap is reached): the site loads as usual. The mountain, the three stops with their saved answers, and Replay all work, since none of them asks a model. A typed question gets "no model could answer right now" with "Try again" (or "Demo limit reached" with the time it opens again), and the order agent says the same.
- **All of Cloudflare is down:** the site itself is served by Cloudflare, so the visitor's browser shows its own "can't reach this site" error. There is no page to show a message on, and nothing we can do about it from inside the site.

## The order the models are asked in
Gemma 4 26B first, then GLM 4.7 Flash, until the model comparison gives an order ([decisions.md](../decisions.md)). It is one line in each part, because the parts share no code (ADR 0008): `MODELS` in `chatbot/src/chatbot/services/live.py` and in `agent/src/agent/services/host.py`. Changing the order is those two lines, plus a price in `PRICES` beside each for a new model.

## Done when
With the demo's cap at $0.01, a few questions on the live chat are answered and then refused with "demo limit reached", and the gateway's page shows the spend. Then the cap is set to $0.50. Written down with the date.
