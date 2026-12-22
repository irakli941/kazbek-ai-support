# Gemini API, free tier

Checked: 21 Dec 2026

The hosted model of the stack. Read from the official pages linked below.

| Fact | Source |
|---|---|
| Free of charge on the free tier, input and output: `gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite` and others | [pricing](https://ai.google.dev/gemini-api/docs/pricing) |
| What the same use would cost on the paid tier, per million tokens in / out: 3.8 Flash $0.75 / $3.75, rising to $1.50 / $7.50 on 1 Jan 2027; 3.5 Flash-Lite $0.30 / $2.50; 3.1 Flash-Lite $0.25 / $1.50 | same |
| Limits are per project: requests per minute, input tokens per minute, requests per day (reset at midnight Pacific time). Google publishes no fixed numbers for text models; the real ones are in [AI Studio](https://aistudio.google.com/rate-limit) | [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) |
| Reusing the start of a prompt ("implicit caching") begins at 4,096 tokens, and the free tier doesn't offer it for 3.5 and 3.1 Flash-Lite. Our prompts have 600 to 2,500 tokens, so it saves us nothing | [caching](https://ai.google.dev/gemini-api/docs/caching), [pricing](https://ai.google.dev/gemini-api/docs/pricing) |
| Georgia is a supported country | [regions](https://ai.google.dev/gemini-api/docs/available-regions) |
| OpenAI-style address: `https://generativelanguage.googleapis.com/v1beta/openai/`, key sent as `Authorization: Bearer`. Streaming, tools and structured output work. Google calls it beta | [OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai) |
| Thinking can't be switched off on Gemini 3 and 4 models, only lowered with `reasoning_effort` | same |
| A message with an empty field another model left, like `function_call: null`, gets the whole chat refused (HTTP 400, "Value is not a struct: null") | seen live on 21 Dec 2026 |
| Tool calls carry `extra_content.google.thought_signature`. The next request is refused unless the message is sent back unchanged | tried on 21 Dec 2026 |
| Each model has its own limit, so a second model still answers when the first says 429 | tried on 21 Dec 2026 |
| `gemini-3.5-flash-lite` allows 500 requests a day on our project. All parts share them. The 429 says so in its text ("per day") | the error of 21 Dec 2026, 11:20 UTC |

## Rules that bind us
From the [terms](https://ai.google.dev/gemini-api/terms):
- **Free-tier text is used to improve Google's products and people may read it.** Send only the fictional shop's data. The chat page says so.
- Users must be 18 or older.
- An app offered to people in the EEA, Switzerland or the UK must use the paid tier. Running the repo with your own key is fine; a hosted demo on our free key isn't.

## When it is down or over its limit
The chatbot answers with Cloudflare's model when there is a key for it, and the page says which one answered. The evals wait and retry, and never mix two models in one result.
