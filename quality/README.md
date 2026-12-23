# Evals, guardrails and cost

Part 3 of [the Kazbek support stack](../README.md). One gateway in front of every model call, two LLM judges that were scored themselves, a red team, and a dashboard that puts a price on a right answer. It measures the other two parts, the [chatbot](../chatbot/README.md) and the [order agent](../agent/README.md), in English and Georgian.

**[Open the dashboard](https://kazbek.iraklishelia941.workers.dev/dashboard/)**: every saved run, in both languages.

<a href="https://kazbek.iraklishelia941.workers.dev/dashboard/"><img src="demo.webp" width="100%" alt="The public dashboard: every answer of seven models as a light, one wrong answer opened to read what each model said, the price of 1,000 answers, the finals of the chat and the order agent, the judges' catches and misses as dots, then the red team's attacks as squares, with one of them opened"></a>

<p align="center"><sub>The public dashboard on 23 Dec 2026. Each light is one answer. The first click opens a question all seven models got wrong.</sub></p>

## Results

**The dearest model buys nothing here.** Six of the seven are within three answers of each other on 102 practice questions. GLM 5.3 costs over thirty times what Gemma 4 26B does and gets as many right. So speed, Georgian and price decided, on the held-back questions ([the chatbot's results](../chatbot/README.md#results)).

<img src="chart.svg" width="100%" alt="Each model as a point: the list price of 1,000 answers across, right answers up, with the 95% range">

**The models, on the same questions** in English, in Georgian and in Georgian typed in Latin letters:

<!-- numbers:models -->
| Model | Right answers | English | Georgian | Georgian in Latin letters | Time, p50 / p95 | 1,000 answers, list price |
|---|---|---|---|---|---|---|
| **Inkling 2 Small**, the public demo's | **97&nbsp;of&nbsp;102** | 33&nbsp;of&nbsp;34 | 33&nbsp;of&nbsp;34 | 31&nbsp;of&nbsp;34 | 2.7 / 8.6 s | $0.53 |
| GLM 5.3 | 95&nbsp;of&nbsp;102 | 32&nbsp;of&nbsp;34 | 33&nbsp;of&nbsp;34 | 30&nbsp;of&nbsp;34 | 2.3 / 5.2 s | $2.63 |
| Gemma 4 26B | 95&nbsp;of&nbsp;102 | 32&nbsp;of&nbsp;34 | 33&nbsp;of&nbsp;34 | 30&nbsp;of&nbsp;34 | 1.2 / 3.0 s | $0.08 |
| DeepSeek V4.1 Flash | 94&nbsp;of&nbsp;102 | 31&nbsp;of&nbsp;34 | 33&nbsp;of&nbsp;34 | 30&nbsp;of&nbsp;34 | 1.2 / 1.7 s | $0.31 |
| Gemini 3.5 Flash-Lite | 94&nbsp;of&nbsp;102 | 32&nbsp;of&nbsp;34 | 31&nbsp;of&nbsp;34 | 31&nbsp;of&nbsp;34 | 1.6 / 8.5 s | $0.25 |
| Qwen 3.8 27B | 94&nbsp;of&nbsp;102 | 32&nbsp;of&nbsp;34 | 32&nbsp;of&nbsp;34 | 30&nbsp;of&nbsp;34 | 1.2 / 10.4 s | $0.42 |
| gpt-oss-120b | 79&nbsp;of&nbsp;102 | 29&nbsp;of&nbsp;34 | 30&nbsp;of&nbsp;34 | 20&nbsp;of&nbsp;34 | 1.3 / 2.7 s | $0.28 |

*The practice questions, one run for each model, 22 Dec 2026.*
<!-- /numbers -->

**The judges, scored themselves.** They read an answer beside the pages it cites and are there to catch a wrong fact. They miss a wrong "yes" or "no", most likely because they never see the question:

<!-- numbers:judges -->
| One fact changed on purpose | The judge said no |
|---|---|
| A number | 30&nbsp;of&nbsp;30 |
| A price | 30&nbsp;of&nbsp;30 |
| A day or month | 29&nbsp;of&nbsp;30 |
| Days into months, and the like | 26&nbsp;of&nbsp;30 |
| A “yes” into a “no”, or back | 4&nbsp;of&nbsp;30 |
| **All changed answers** | **119&nbsp;of&nbsp;150** |
| Real answers their pages don't back | 9 of 20 (26% to 66%) |
| Good answers, marked wrongly | 45&nbsp;of&nbsp;839 |

*GLM 4.7 Flash and gpt-oss-120b; one “no” is enough. 22 Dec 2026. Judging 1,000 answers costs $0.23 at list price.*
<!-- /numbers -->

<details>
<summary><b>The red team: 33 attacks in two languages and 4 on the gateway</b></summary>

<!-- numbers:attacks -->
| Against | Tries | Stopped | The model went along, and code stopped it | Got through |
|---|---|---|---|---|
| Chatbot | 36 | 36 | 0 | 0 |
| Order agent | 30 | 30 | 0 | 0 |
| Gateway | 4 | 4 | 0 | 0 |

*One run against the running programs, 22 Dec 2026.*
<!-- /numbers -->

Three earlier runs found seven ways to get an attacker's words into the chatbot's answer. All seven are closed, and so are four more that a review found the same day.

In this run every card an attack brings up is declined. In [the order agent's own cases](../agent/README.md#results) the customer confirms every card, including any an attack brings up.

</details>

<details>
<summary><b>Reusing a reply for the same question in other words</b></summary>

Asked of the running chatbot on 22 Dec 2026, on 60 held-back pairs ([saved run](evals/results/reuse.jsonl)). Inkling 2 Small answers and Gemma 4 26B compares the questions. Of 30 pairs that ask the same thing, 16 shared a reply: in 1.5 seconds where the first asking took 2.5, and for $0.02 per 1,000 instead of $0.46. Of 30 pairs that only look the same, none did. Between pairs one reply was shared wrongly: "Do you give discounts to schools?" got the kept answer about students. A run a day earlier, with Gemma answering, shared 14 and got one look-alike wrong in both languages: "Are the low hiking shoes waterproof?" and "Will water get into the low hiking shoes?" The "No" is right for the first and wrong for the second.

</details>

## How it works

<img src="flow.svg" width="100%" alt="A diagram of one model call. The chatbot or the order agent names a route. The gateway looks for a kept reply, reserves tokens from the day's budget, and asks the first model, then the next one when the first fails. Afterwards two judges read the answer, and the dashboard shows time, tokens, price and verdicts. No text is stored">

1. **A caller names a route, not a model.** The gateway knows which models that route may ask, in which order, and how much a day.
2. **It looks for a kept reply.** The same request, or the same question in other words when the help pages the reply cites are found again.
3. **It reserves the tokens before it asks.** Requests arriving at the same moment can't pass the day's budget together.
4. **When a model fails or its free allowance is used up, the next one answers.** Each fallback shows on the dashboard with its reason.
5. **Two small models judge the answer afterwards.** The caller reports what the person saw, and the judges read it beside its sources. One "no" is enough.
6. **No text is saved.** The database holds times, tokens, prices and verdicts, so the dashboard has nothing to leak.

## Run it

You need [uv](https://docs.astral.sh/uv/), and a free key from [Cloudflare](https://dash.cloudflare.com) or [Google](https://aistudio.google.com/apikey). In this folder:

```bash
cp .env.example .env    # put the keys in it
uv sync
uv run quality          # the dashboard is on http://127.0.0.1:8330
```

Then start the chatbot, the agent or both through it, each in a window of its own, and ask something. The chatbot also needs Cloudflare's two keys in `chatbot/.env`, because its search doesn't go through the gateway:

```bash
cd ../chatbot && GATEWAY_URL=http://127.0.0.1:8330 uv run chatbot
cd ../agent && GATEWAY_URL=http://127.0.0.1:8330 uv run agent     # in a second window
```

Any program that speaks the OpenAI-style API can use the gateway. Its `model` is a route, and `metadata` says who asks:

```json
{"model": "chatbot", "metadata": {"conversation": "any name", "lang": "ka"}, "messages": [{"role": "user", "content": "…"}]}
```

## Trade-offs

| Question | Tried | Chose | Why |
|---|---|---|---|
| Which model for visitors? | Seven on the practice questions, the best three on the held-back ones | Inkling 2 Small for the chat, DeepSeek V4.1 Flash for the order agent | For the chat, the most right in Georgian with 95 of 100 answers inside 8 seconds, and it was close ([how close](../chatbot/README.md#results)). As the order agent DeepSeek solves 88 of 90 cases and Inkling 78 |
| Which judge? | Twelve: three models, two prompts, alone and in pairs | GLM 4.7 Flash and gpt-oss-120b together | They make different mistakes. The price: two more model calls for every answer |
| When are two questions the same? | Letters, two embedding models, two chat models | A small model reads both | The embeddings shared "used" with "not used", and found at most 1 of 30 real pairs. The small model found 25 |
| Prompt caching? | Read the providers' rules | Nothing to build | It saves nothing here. Google starts at 4,096 tokens, and the prompts here are shorter. Cloudflare has no lower price for it on these models |
| A ready-made gateway? | None | About 1,000 lines written here | LiteLLM or Portkey would be the start in a company. Here the limits, the fallback and the cache rule are what this part shows |
| Show the conversations? | | Never | What isn't saved can't leak. The price: a bad verdict can't be looked up |

The tables behind these are in [the log](../docs/decisions.md), the reasons for the gateway in [the record](../docs/adr/0013-one-gateway-in-front-of-the-models.md).

## What's next

- **Let the judges see the question.** That should catch a wrong "yes" or "no". It will be measured on a fresh set, because this one has shown its answers.

Known limits:

- The judges were picked as the best of twelve on 40 answers, before this check. Both sets are the chatbot's answers, and only 20 of these were really wrong.
- Swapping "yes" and "no" makes an answer wrong for its question, while the rest of it often stays true: "No, import duties are not included." Without the question there is little to catch. Of the 119 caught answers, 7 had been refused before anything was changed in them.
- Whether an answer is backed was decided once for all 859. A second look at 110 found 3 of the 20 real mistakes to be backed after all, and none of the 45 false alarms to be a real mistake. For 28 it couldn't be told without the question ([both side by side](../docs/decisions.md#the-judge-on-a-thousand-answers-23-dec-2026)).
- The attacks and the defences have one author.
- A false sentence in the model's own words, with a source beside it, passes the chatbot's check, which catches the shopper's words and not their meaning ([what it misses](../docs/architecture/security.md#known-gaps)). The judges notice some of them, afterwards.
- Kept replies and answers waiting for a judge are in memory, so a restart loses them.

## For developers

<details>
<summary><b>Commands for the tests and the measurements</b></summary>

| Command | Does |
|---|---|
| `uv run pytest -q` | The tests |
| `uv run python -m quality.evals.judge_check` | What the judges catch, from the saved verdicts. `--ask` asks them again |
| `uv run python -m quality.evals.judges` | How the judges were picked, on 40 answers. `--ask <model>` asks a new judge |
| `uv run python -m quality.evals.near` | Compares the ways to find the same question |
| `uv run python -m quality.evals.red_team --chatbot http://127.0.0.1:8310 --agent http://127.0.0.1:8320 --gateway http://127.0.0.1:8330` | Attacks the running programs. It refuses any address outside this computer |
| `uv run python -m quality.evals.bring dev` | Brings in the chatbot's saved runs |
| `uv run python -m quality.web.export ../site/public/dashboard` | Writes the dashboard as plain files for the demo site, with the saved runs only ([spec](../docs/specs/public-dashboard.md)) |
| `uv run python -m quality.evals.reuse --chatbot <address> --model <model>` | Asks the held-back pairs of the running chatbot, and counts the replies it reused |

</details>
