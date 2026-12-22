# 0013. One gateway in front of the models, and it keeps no text

## Status
Accepted, 21 Dec 2026.

## Context
Two parts call models, each with its own list of fallbacks and no idea what the other has used. The free allowances are shared: 500 requests a day on one model, 10,000 neurons on another provider. Quality and cost have to be seen for every conversation. The parts may not import each other (ADR 0008), and the chatbot's page promises to forget what was asked.

## Decision
- **A program of its own** in `quality/` that speaks the OpenAI-style API the parts already speak (ADR 0006). A part is pointed at it with `GATEWAY_URL`. Without that setting it works alone, as before.
- **The parts name a route, not a model.** Which models a route uses, in which order, with which limits and which cache, is one table in the gateway.
- **The parts say what the person saw** in a second call, `POST /v1/outcomes`. The gateway can't know it: a part checks a reply before it shows it, and sometimes asks no model at all.
- **Text stays in memory.** The database holds times, counts, prices, model names and verdicts. The cache and the text waiting for the judge are lost when the program stops, and that is accepted.
- **One key** that every caller sends. It also stops other websites from using the gateway through a visitor's browser.
- **The dashboard is in the same program** and only reads.

## Not done, and why
- **A ready-made gateway** (LiteLLM, Portkey, Cloudflare AI Gateway). In a company, one of them would be the start. Here the limits, the fallback and the rule for near-same questions are what this part shows.
- **A shared Python package** for calling models. The parts would have to be published together.
- **OpenTelemetry.** A trace here is one request and its tries. Two tables hold that, and there is no collector to send it to.

## Consequences
- One more program to start, and when it is off, a part that uses it can't answer. The page says so and offers to try again.
- An answer that was never judged before a restart stays unjudged. It is counted as that.
- Nobody can look up what a badly rated conversation said. To find out why, ask the test set.
