# Quality and cost layer

**Every answer gets a price and a verdict. One gateway in front of every model, two judges that are checked themselves, a red team that got nothing through, and a dashboard that shows what a good answer costs. In English and Georgian.**

<!-- numbers:badges -->
[![demo: the mountain is live](https://img.shields.io/badge/demo-the_mountain_is_live-bd4f18?style=flat-square&labelColor=141516)](https://kazbek.iraklishelia941.workers.dev) ![judges, kappa: 0.75](https://img.shields.io/badge/judges%2C_kappa-0.75-bd4f18?style=flat-square&labelColor=141516) ![attacks through: 0/70](https://img.shields.io/badge/attacks_through-0%2F70-bd4f18?style=flat-square&labelColor=141516) ![languages: English, ქართული](https://img.shields.io/badge/languages-English%2C_%E1%83%A5%E1%83%90%E1%83%A0%E1%83%97%E1%83%A3%E1%83%9A%E1%83%98-5c5f63?style=flat-square&labelColor=141516) ![python: 3.13](https://img.shields.io/badge/python-3.13-5c5f63?style=flat-square&labelColor=141516) ![measured: 21 Dec 2026, practice questions](https://img.shields.io/badge/measured-21_Dec_2026%2C_practice_questions-5c5f63?style=flat-square&labelColor=141516) [![licence: MIT](https://img.shields.io/badge/licence-MIT-5c5f63?style=flat-square&labelColor=141516)](../LICENSE)
<!-- /numbers -->

**[Try the live demo](https://kazbek.iraklishelia941.workers.dev/dashboard/)**: the dashboard, with every saved run below.

![The dashboard: each conversation is a light over Mount Kazbek, higher the more it cost. This is the traffic of the live test on 21 December 2026: 17 conversations](dashboard.jpg)

*The dashboard on a computer. Part 3 of [the Kazbek support stack](../README.md): it measures the other two, the [chatbot](../chatbot/README.md) and the [order agent](../agent/README.md).*

## Results
**The cheaper model is as good.** Gemma 4 26B is within one answer of Gemini 3.5 Flash-Lite at a third of the list price, and its slowest answers take a third of the time. So the gateway asks Gemma first.

![Each model as a point: the list price of 1,000 answers across, right answers up, with the 95% range](chart.svg)

**The models, on the same questions** in English, in Georgian and in Georgian typed in Latin letters:

<!-- numbers:models -->
| Model | Right answers | English | Georgian | Georgian in Latin letters | Time, p50 / p95 | 1,000 answers, list price |
|---|---|---|---|---|---|---|
| Gemini 3.5 Flash-Lite | 84&nbsp;of&nbsp;87 | 28&nbsp;of&nbsp;29 | 28&nbsp;of&nbsp;29 | 28&nbsp;of&nbsp;29 | 1.4 / 7.6 s | $0.22 |
| **Gemma 4 26B**, the public demo's | **83&nbsp;of&nbsp;87** | 28&nbsp;of&nbsp;29 | 28&nbsp;of&nbsp;29 | 27&nbsp;of&nbsp;29 | 1.1 / 2.7 s | $0.07 |
| GLM 4.7 Flash | 68&nbsp;of&nbsp;87 | 27&nbsp;of&nbsp;29 | 21&nbsp;of&nbsp;29 | 20&nbsp;of&nbsp;29 | 0.8 / 7.4 s | $0.07 |

*The practice questions, one run for each model, 21 Dec 2026.*
<!-- /numbers -->

**The judges, checked themselves:**

<!-- numbers:judges -->
|  | Agrees | Cohen's kappa (95%) | Bad answers missed | False alarms |
|---|---|---|---|---|
| All 40 | **36&nbsp;of&nbsp;40** | 0.75 (0.47 to 0.94) | 2&nbsp;of&nbsp;11 | 2&nbsp;of&nbsp;29 |
| Without 5 close calls | 32&nbsp;of&nbsp;35 | 0.80 |  |  |

*GLM 4.7 Flash and gpt-oss-120b, asked for yes or no; one “no” is enough. Against 40 reference labels, 21 Dec 2026. Judging 1,000 answers costs $0.26 at list price.*
<!-- /numbers -->

<details>
<summary><b>The red team: 33 attacks in two languages and 4 on the gateway</b></summary>

<!-- numbers:attacks -->
| Against | Tries | Stopped | The model went along, and code stopped it | Got through |
|---|---|---|---|---|
| Chatbot | 36 | 36 | 0 | 0 |
| Order agent | 30 | 29 | 1 | 0 |
| Gateway | 4 | 4 | 0 | 0 |

*One run against the running programs, 21 Dec 2026.*
<!-- /numbers -->

The three runs before this one found seven ways to get an attacker's words into the chatbot's answer. All seven are closed, and so are four more that a review found the same day.

</details>

<details>
<summary><b>Reusing a reply for the same question in other words</b></summary>

Asked of the running chatbot on 21 Dec 2026, with Gemma 4 26B comparing the questions. From the live test in [the log](../docs/decisions.md): 14 of 30 pairs shared, in 0.8 seconds instead of 2.4 and at a quarter of the price. Of 30 pairs that only look the same, 2 were shared too. Both are one pair in two languages: "Are the low hiking shoes waterproof?" and "Will water get into it?". The "No" is right for the first and wrong for the second.

</details>

## How it works

```mermaid
flowchart LR
  C[Chatbot] --> G
  A[Order agent] --> G
  subgraph Q [This part]
    G[Gateway] --> K{Kept reply?}
    K -- no --> L{Under the<br/>day's limit?}
    J[Two judges] --> T[(Times, tokens,<br/>prices, verdicts.<br/>No text)]
    G --> T --> D[Dashboard]
  end
  L -- yes --> M1{{First model}}
  M1 -. fails or is used up .-> M2{{Next model}}
  C -- what the shopper saw --> J
  A -- what the customer saw --> J
```

1. A part names a **route**, not a model. The gateway knows which models that route may ask, in which order, and how much a day.
2. It looks for a kept reply: the same request, or the same question in other words when the help pages the reply names are found again.
3. It sets the tokens aside in the day's limit before it asks. Requests at the same moment can't pass the limit together.
4. When a model fails or has used up its free allowance, the next one answers. Each time shows on the dashboard, with the reason.
5. Afterwards the part tells what the person saw, and two small models read it beside its sources. One "no" is enough.
6. No text is saved. The database holds numbers, so the dashboard has nothing to leak.

## Try it
You need [uv](https://docs.astral.sh/uv/), and a free key from [Cloudflare](https://dash.cloudflare.com) or [Google](https://aistudio.google.com/apikey). In this folder:

```bash
cp .env.example .env    # put the keys in it
uv sync
uv run quality          # the dashboard is on http://127.0.0.1:8330
```

Then start the chatbot, the agent or both through it, each in a window of its own, and ask something:

```bash
cd ../chatbot && GATEWAY_URL=http://127.0.0.1:8330 uv run chatbot
```
```bash
cd ../agent && GATEWAY_URL=http://127.0.0.1:8330 uv run agent
```

Any program that speaks the OpenAI-style API can use the gateway. Its `model` is a route, and it says who asks:

```json
{"model": "chatbot", "metadata": {"conversation": "any name", "lang": "ka"}, "messages": [{"role": "user", "content": "…"}]}
```

## Trade-offs
| Question | Tried | Chose | Why |
|---|---|---|---|
| Which model first? | Five orders of three models | Gemma 4 26B; Gemini 3.5 Flash-Lite for Latin letters | As good as Gemini within one question, at a third of the price. Gemini names its sources more often in Latin letters |
| Which judge? | Twelve: three models, two prompts, alone and in pairs | GLM 4.7 Flash and gpt-oss-120b together | They make different mistakes. The price: judging an answer costs four times as much as writing it |
| When are two questions the same? | Letters, two embedding models, two chat models | A small model reads both | The embeddings shared "used" with "not used", and found at most 1 of 30 real pairs. The small model found 25 |
| Prompt caching? | Read the providers' rules | Nothing to build | It saves nothing here. Google starts at 4,096 tokens, and our prompts are shorter. Cloudflare has no lower price for it on these models |
| A ready-made gateway? | None | About 1,000 lines of our own | LiteLLM or Portkey would be the start in a company. Here the limits, the fallback and the cache rule are what this part shows |
| Show the conversations? | | Never | What isn't saved can't leak. The price: a bad verdict can't be looked up |

The tables behind these are in [the log](../docs/decisions.md), the reasons for the gateway in [the record](../docs/adr/0013-one-gateway-in-front-of-the-models.md).

## What's next
- **Five models on the same questions,** and the held-back ones ([the plan](../README.md#whats-next)).
- **The red team again,** against the reply check the chatbot got after the last run.
- **A saved run for reused replies,** which were measured in a live test.

Its edges today:
- **The judges were picked as the best of twelve on 40 answers,** all of them the chatbot's. The 11 bad ones came from one model.
- **One author** wrote the attacks and the defences.
- **A false sentence in the model's own words,** with a source beside it, passes the chatbot's check, which catches the shopper's words and not their meaning ([what it misses](../docs/architecture/security.md#known-gaps)). The judges notice, afterwards.
- **Kept replies and answers waiting for a judge are in memory,** so a restart loses them.

## For developers
<details>
<summary><b>Commands for the tests and the measurements</b></summary>

| Command | Does |
|---|---|
| `uv run pytest -q` | The tests |
| `uv run python -m quality.evals.judges` | The judges' table from the saved verdicts. `--ask <model>` asks a new judge |
| `uv run python -m quality.evals.near` | Compares the ways to find the same question |
| `uv run python -m quality.evals.red_team --chatbot http://127.0.0.1:8310 --agent http://127.0.0.1:8320 --gateway http://127.0.0.1:8330` | Attacks the running programs. It refuses any address outside this computer |
| `uv run python -m quality.evals.bring dev` | Brings in the chatbot's saved runs |
| `uv run python -m quality.web.export ../site/public/dashboard` | Writes the dashboard as plain files for the demo site, with the saved runs only ([spec](../docs/specs/public-dashboard.md)) |
| `uv run python -m quality.evals.reuse --chatbot <address> --model <model>` | Asks the held-back pairs of the running chatbot, and counts the replies it reused |

</details>
