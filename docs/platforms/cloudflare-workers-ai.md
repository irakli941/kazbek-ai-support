# Cloudflare Workers AI, free plan

Checked: 21 Dec 2026

The free place for the hosted demo's model, because Google's free tier leaves out visitors from the EEA, Switzerland and the UK. Several open models behind one key.

| Fact | Source |
|---|---|
| 10,000 "neurons" a day are free, reset at 00:00 UTC. Beyond that, calls fail with an error on the free plan; nothing is billed | [pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) |
| Neurons per million tokens in / out: `@cf/google/gemma-4-26b-a4b-it` 9,091 / 27,273; `@cf/zai-org/glm-4.7-flash` 5,500 / 36,400; `@cf/openai/gpt-oss-120b` 31,818 / 68,182 | same |
| A long prompt that starts the same is read faster when requests carry the same `x-session-affinity` header. The price list has no cheaper price for it on the models we use, so it saves time, not money | [prompt caching](https://developers.cloudflare.com/workers-ai/features/prompt-caching/), [pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) |
| One judgement by our pair of judges takes about 24 neurons, four times an answer | our run of 40 answers, 21 Dec 2026, and the prices above |
| Past the free part, on the paid plan: $0.011 per 1,000 neurons. That is the list price we show | same |
| One of our answers reads about 630 tokens and writes 37 on Gemma 4 26B, which is 6.7 neurons: about 1,400 free answers a day | our run of 87 questions, 21 Dec 2026, and the prices above |
| OpenAI-style address: `https://api.cloudflare.com/client/v4/accounts/<account id>/ai/v1` | [OpenAI compatibility](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/) |
| Models come and go: `@cf/qwen/qwen3-30b-a3b-fp8` was still on the pricing page and answered 410, gone since 20 Nov 2026 | tried, 21 Dec 2026 |
| Open models think aloud first unless told not to. Gemma 4 26B took 4.8 s and 5.5 neurons for one short answer, and 1.3 s and 0.65 neurons with `"chat_template_kwargs": {"enable_thinking": false}` | tried, 21 Dec 2026 |
| The allowance is per account, so all three parts and every test run share it | same as the first row |
| Workers Paid, $5 a month, keeps the 10,000 free neurons a day and charges $0.011 for each 1,000 beyond, with no cap of Cloudflare's own on AI use | same, read 22 Dec 2026 |
| `@cf/deepseek-ai/deepseek-v4.1-flash-1214`: 27,273 / 109,091 neurons per million tokens. Paid plan only. Tool calls, no data kept, thinking set with `reasoning_effort` (`none`, `low`, `high`). MIT licence | [the model's page](https://developers.cloudflare.com/workers-ai/models/deepseek-v4.1-flash-1214/), 22 Dec 2026 |
| `@cf/zai-org/glm-5.3-flash` (13,636 / 45,455) and `@cf/google/gemma-3-12b-it` are on the pricing page and not among the catalogue's 54 models: "deprecated, removed, or not found". No Gemma 4 12B either | [the catalogue](https://developers.cloudflare.com/workers-ai/models/), 22 Dec 2026 |
| `@cf/openai/gpt-oss-20b`: $0.20 / $0.30 a million tokens. `@cf/qwen/qwen3.8-27b`: $0.45 / $3.20. Its page's least thinking is `low`, but `chat_template_kwargs: {enable_thinking: false}` turns it off: 10 tokens and about 1 second for a one-line answer, against 90 tokens and about 4 seconds on `low` | its model page, and tried, 22 Dec 2026 |
| `@cf/thinkingmachines/inkling-2-small`: $0.30 / $1.00 a million tokens, paid plan only, no data kept, Apache 2.0. `reasoning_effort` goes from `none` to `max` on its page, but `none`, `minimal` and `enable_thinking: false` all gave the same hidden thinking, billed as output: about 230 tokens an answer | [its page](https://developers.cloudflare.com/workers-ai/models/inkling-2-small/), and tried, 22 Dec 2026 |
| A used-up day answers with the words "used up your daily free allocation". The status code wasn't noted, so our runners go by the words | seen 22 Dec 2026 |

## Rules that bind us
- Cloudflare doesn't train on what is sent and, for plain calls, doesn't keep it ([data usage](https://developers.cloudflare.com/workers-ai/platform/data-usage/)). Better for a public demo than Gemini's free tier.
- No limit on where visitors come from was found on those pages. Each open model has its own licence. The demo's chat runs Inkling 2 Small (Apache 2.0) and its order agent DeepSeek V4.1 Flash (MIT), picked by a comparison of seven ([decisions.md](../decisions.md)); Llama 4 is left out until its licence is checked for the EU.
- Some models on the list need a paid plan. Don't pick one of those.

## When it is over its limit
Every call fails until 00:00 UTC. The demo's own daily cap must stop before that, so a visitor sees "demo limit reached" instead of an error.

## Looked at and turned down
- **Groq, free plan:** its limits page now shows 100 requests a day per model, too few for a demo ([rate limits](https://console.groq.com/docs/rate-limits)).
- **OpenRouter's free models:** 50 requests a day unless you buy credit.
- **Mistral's free plan:** the help page is gone, and other sites say the free API ended or trains on what is sent.
