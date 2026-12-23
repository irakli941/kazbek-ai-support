# Quality: the model gateway
Status: tested live (21 Dec 2026, in the desktop app's browser: both parts through it, a kept reply, a fallback, a limit reached, and the program switched off. Left for the overnight run: the numbers on the held-back questions)

## What people get
One address between the other two parts and every model. It answers when the first model can't, stops before a free allowance runs out, asks a model only when it has to, and writes down what each request cost.

## How it works
A program in `quality/`, on port 8330, that speaks the same OpenAI-style language the parts already use ([ADR 0013](../adr/0013-one-gateway-in-front-of-the-models.md)). A part names a **route** where it used to name a model, and adds who asks in the standard `metadata` field:

```
{"model": "chatbot", "metadata": {"conversation": "…", "step": "answer", "lang": "latin"}, "messages": …}
```

What happens to one request, in this order:
1. **Checked.** Key, route, size. Anything odd is refused with a reason.
2. **Traced.** One row is saved before anything else happens: when, which route, step, language and conversation. Never the text.
3. **Cache.** Only for routes that allow it. Hit: answered in a few milliseconds, no model asked.
4. **Budget.** Each route may use so many requests and tokens a day. The tokens a request could use at most are set aside first and corrected afterwards, so requests at the same moment can't pass the limit together.
5. **Models, in the route's order.** The first good reply wins. Every try is a row: model, how it ended, time, tokens.
6. **Settled.** Tokens, list price, time and the model that answered are added to the row.

| Route, step | Who may cache | Models in order (own computer) | On the public demo |
|---|---|---|---|
| `chatbot`, English and Georgian | exact and near-same questions | Gemma 4 26B, Gemini 3.5 Flash-Lite, local, GLM 4.7 Flash | Inkling 2 Small, DeepSeek V4.1 Flash, Gemma 4 26B |
| `chatbot`, Georgian in Latin letters | same | Gemini 3.5 Flash-Lite, Gemma 4 26B, local, GLM 4.7 Flash | Inkling 2 Small, DeepSeek V4.1 Flash, Gemma 4 26B |
| `agent`, `agent` research | nothing: answers depend on one customer's orders | Gemini 3.5 Flash-Lite, 3.1 Flash-Lite, Gemma 4 26B, local | DeepSeek V4.1 Flash, Inkling 2 Small, Gemma 4 26B |
| `judge`, `second-judge` | exact | one checked model each, GLM 4.7 Flash and gpt-oss-120b, never another ([quality-judges.md](quality-judges.md)) | the same |

**Fallback.** Next model on: no answer in time, 408, 429, 5xx, an empty or cut-off reply, or one the provider stopped. A model that says its day is used up rests until its day starts again; one that is only busy rests as long as it asks, at most a minute. A resting model is skipped, and that is a fallback too: each one shows on the dashboard with its reason. When all rest or fail, the answer is 503 with when to come back. A model on this computer that isn't running sets no such time: nobody knows when it is started.

**For a measurement,** `ONLY_MODEL` names the one model that answers the chatbot and the agent, with none behind it: when it is used up the answer is 503, and the run that asked stops and carries on later ([ADR 0017](../adr/0017-an-eval-step-asks-one-model.md)). The judges stay the two they are.

**Caching, three kinds.**
| Kind | What it does | Rule |
|---|---|---|
| Exact | The same request again gets the same reply | The key is a hash of everything sent, passages included. A changed help page is a new key |
| Near-same (semantic) | A question worded a little differently gets the reply of the first | Only when search found every page the reply names for the new question too, the best page is the same one, both hold the same numbers, and Gemma 4 26B, which reads both, says one answer fits both. It is asked about one kept question only, the most alike in letters. No answer in 3 seconds means no. The marks [1] and [2] are moved to where the pages are now |
| Prompt | The provider reuses the start of a long prompt | Nothing to build: we keep what repeats at the front, name the conversation to Cloudflare, and count what the provider reports |

Both caches live in memory, 1,000 replies, one day.

**Routing.** By the kind of question the part names, from the table above. Measured below.

## Rules it must follow
- **Text is never written to disk or to a log** by the gateway. The chatbot's page promises to forget the question.
- Limits hold for every order of requests: a property test.
- A repeated outcome or trace id never counts twice.
- Google's free tier is not for visitors from the EEA, the UK and Switzerland ([platforms/gemini.md](../platforms/gemini.md)). `PUBLIC_DEMO=true` takes every Google model out of every list, and the program won't start in that mode with the example key.
- No model runs on the Mac (the owner, 22 Dec 2026): every route lists hosted models only.

## Compared
**Routing, on the saved answers of the 87 practice questions** (21 Dec 2026, no new calls). A mistake is a missing fact, a refusal where the page has the answer, or an answer where it doesn't.

| English / Georgian / Latin letters | Mistakes | List price, 1,000 questions |
|---|---|---|
| Gemini 3.5 Flash-Lite for all | 3 | $0.216 |
| Gemma 4 26B for all | 4 | $0.066 |
| GLM 4.7 Flash for all | 19 | $0.067 |
| **Gemma / Gemma / Gemini** | 3 | $0.123 |
| GLM / Gemma / Gemini | 4 | $0.117 |

Three against four is no real difference on 87 questions. What decides is that Gemma is behind on sources in Latin letters (81% against 100%), and that this order asks Gemini, with its 500 requests a day, for a third of the questions only.

**Near-same questions:** letter overlap, two embedding models and two chat models, on pairs that mean the same and pairs that only look it, in both languages. No limit on the embeddings was safe, so a chat model reads both questions. The table is in [decisions.md](../decisions.md).

## Edge cases
- The model that compares two questions is down or slow: no near-same hit, the question goes on.
- The program stops in the middle: at the next start open rows are marked failed. Tokens set aside stay counted, so the limit errs on the safe side.
- A chat goes from one provider to another in the middle: each gets only the extra fields it knows, and no empty ones. Gemini refuses a whole chat for one of them.
- The day's limit is reached, or every model has used up its day: the chatbot says when it opens again, and offers no "Try again". It takes any wait over five minutes for that. The agent says that no model answered, and keeps what was written. It doesn't say when to come back yet.
- `HOSTS` names the page for visitors. The parts still reach the gateway as `127.0.0.1` and `localhost`.
- Streaming is asked for: refused. No part uses it.
- The gateway is off: a part set to use it says "no model answered" and offers to try again. Without `GATEWAY_URL` a part talks to its models itself, as before.

## Settled while grilling
- **LiteLLM, Portkey or Cloudflare's own AI Gateway instead?** They do this and more, and in a company one of them would be the start. Here the limits, the fallback and the cache rule are what the part shows, and none knows which help pages a kept reply rests on. About 1,000 lines.
- **Why must the pages it names be there for a near-same hit?** The reply says "[2]". With other passages, 2 is another page, and the shopper would get a wrong source that looks right. So the part sends a hash of each passage and its instructions in `metadata.sources`. A changed page or prompt is a new hash. The first rule asked for the same passages in the same order. The live test showed that this holds for 2 of 60 pairs, so it was replaced.
- **Can one visitor poison the cache for the next?** They would need the same best page, the same numbers and the same meaning, and a reply the chatbot's own check still lets through. That check looks for the asker's own words, and the next asker didn't write them. So the gateway hands back the question a shared reply was written for, and the chatbot checks against both. The review found this; the red team's cache attack has a number in it and never got that far ([decisions.md](../decisions.md)).
- **Does a cached reply leak a person's words?** Only the chatbot is cached, its replies come from the shop's pages, and "Why this answer" says only that the reply was kept, not from whom or in which words. The first question goes back to the chatbot's program for its check, and is neither shown nor saved there.
- **Is prompt caching worth it here?** Google starts at 4,096 tokens and doesn't offer it on the free tier for Flash-Lite. Our prompts have 600 to 2,500. Cloudflare lists no discount for the models we use. So it saves nothing today, and the README says so.
- **A fallback that was never measured?** Each model of the chatbot's two lists has its own row on the same questions. The agent's third, Gemma 4 26B with tools, is measured before it goes on the demo.
- **Which hard blocks does this need?** None new. The keys stay in `.env`, which is blocked.

## Done when
Live in a browser, both parts through the gateway: an answer in English and one in Georgian, the same question again from the cache, a near-same one, a model that fails and the next one answering, and a limit reached. Each shows on the dashboard.
