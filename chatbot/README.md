# Store knowledge chatbot

**Ask a shop anything, in English, in Georgian, or in Georgian typed in Latin letters. Every answer shows the page it comes from, and when the pages don't say, neither does the chatbot.**

<!-- numbers:badges -->
[![demo: the mountain is live](https://img.shields.io/badge/demo-the_mountain_is_live-bd4f18?style=flat-square&labelColor=141516)](https://kazbek.iraklishelia941.workers.dev) ![right answers: 83/87, Gemma 4 26B](https://img.shields.io/badge/right_answers-83%2F87%2C_Gemma_4_26B-bd4f18?style=flat-square&labelColor=141516) ![languages: English, ქართული](https://img.shields.io/badge/languages-English%2C_%E1%83%A5%E1%83%90%E1%83%A0%E1%83%97%E1%83%A3%E1%83%9A%E1%83%98-5c5f63?style=flat-square&labelColor=141516) ![python: 3.13](https://img.shields.io/badge/python-3.13-5c5f63?style=flat-square&labelColor=141516) ![measured: 21 Dec 2026, practice questions](https://img.shields.io/badge/measured-21_Dec_2026%2C_practice_questions-5c5f63?style=flat-square&labelColor=141516) [![licence: MIT](https://img.shields.io/badge/licence-MIT-5c5f63?style=flat-square&labelColor=141516)](../LICENSE)
<!-- /numbers -->

**[Try the live demo](https://kazbek.iraklishelia941.workers.dev)**: press a customer's question on the mountain, or type your own at [`?ask`](https://kazbek.iraklishelia941.workers.dev/?ask). On your computer it takes [three commands](#try-it).

![A shopper asks whether worn boots can go back, opens "Why this answer", then asks a second question in Georgian](demo.gif)

*The chat page on a computer, recorded on 21 Dec 2026 with Gemma 4 26B. Typing and waiting are shortened.*

Part 1 of [the Kazbek support stack](../README.md). The shop, [Kazbek](../store/README.md), is made up.

## Results
**English hides the difference between models.** All three get 27 or 28 of 29 English questions right. In Georgian they spread from 28 down to 21, and in Georgian typed in Latin letters down to 20.

![Right answers of each model in English, in Georgian and in Georgian typed in Latin letters](chart.svg)

<!-- numbers:answers -->
| Model | Right answers | English | Georgian | Georgian in Latin letters | Time, p50 / p95 |
|---|---|---|---|---|---|
| Gemini 3.5 Flash-Lite | 84&nbsp;of&nbsp;87 | 28&nbsp;of&nbsp;29 | 28&nbsp;of&nbsp;29 | 28&nbsp;of&nbsp;29 | 1.4 / 7.6 s |
| **Gemma 4 26B**, the public demo's | **83&nbsp;of&nbsp;87** | 28&nbsp;of&nbsp;29 | 28&nbsp;of&nbsp;29 | 27&nbsp;of&nbsp;29 | 1.1 / 2.7 s |
| GLM 4.7 Flash | 68&nbsp;of&nbsp;87 | 27&nbsp;of&nbsp;29 | 21&nbsp;of&nbsp;29 | 20&nbsp;of&nbsp;29 | 0.8 / 7.4 s |

*The practice questions, one run for each model, 21 Dec 2026.*
<!-- /numbers -->

An answer is right when it has the expected fact, or cites the right section where no single fact is expected, or says "I don't know" to a question the pages don't cover. Code checks all three, so anyone can run them again.

<details>
<summary><b>Search, before any model is asked</b></summary>

<!-- numbers:search -->
|  | English | Georgian | Georgian in Latin letters |
|---|---|---|---|
| The right section comes first | 28&nbsp;of&nbsp;30 | 27&nbsp;of&nbsp;30 | 27&nbsp;of&nbsp;30 |
| It is among the first five | 29&nbsp;of&nbsp;30 | 29&nbsp;of&nbsp;30 | 29&nbsp;of&nbsp;30 |
| Mean reciprocal rank | 0.95 | 0.93 | 0.93 |

*The search gate's baseline: the practice questions the pages can answer, saved 21 Dec 2026.*
<!-- /numbers -->

</details>

## How it works

```mermaid
flowchart TD
  Q[Question] --> L{Georgian in Latin letters?}
  L -- yes --> C[Turn into Georgian letters] --> S
  L -- no --> S[Keyword search and meaning search]
  S --> F[Merge the two rankings, best 10]
  F --> R[Reranker orders them, best 5]
  R --> T{Is the best one close enough?}
  T -- no --> U["I don't know. No model is asked"]
  T -- yes --> M[Hosted model, or the other host's when it fails]
  M --> K{Is there a sentence that cites a passage it was given?}
  K -- no --> U
  K -- yes --> A[Answer with its sources]
```

<details>
<summary><b>What each step does, and why</b></summary>

- **No source, no answer.** The prompt asks for a citation, and code checks it. A reply without a valid one never reaches the shopper, whatever the model wrote, and a sentence without one is cut out ([what that misses](../docs/architecture/security.md#known-gaps)).
- **"Why this answer" opens under every reply.** It shows what was searched for, the five passages with their scores, the ones cited, and the model's time, tokens and cost. Take a cited passage out and the question is asked again without it, with both answers side by side.
- **It can ask through [part 3](../quality/README.md).** With `GATEWAY_URL` set, the gateway there picks the model, keeps to a daily limit, reuses replies, and has two judges read each answer.
- **A failure is not "I don't know".** When no model answers, the page says so and offers to try again.
- **Georgian the way people type it.** "ra girs mitana" is read as "რა ღირს მიტანა" before the search, by a small letter model learned from the shop's own pages.
- **Limits for a public demo are built in.** A limit per visitor and a cap per day protect the free quota, and the page tells the visitor when to come back.

</details>

## Try it
You need [uv](https://docs.astral.sh/uv/). The first start downloads about 5 GB of search models.

```bash
cd chatbot && uv sync
```
```bash
cp .env.example .env   # then add a free Gemini key, or a Cloudflare token and account id
```
```bash
uv run chatbot         # then open http://localhost:8310
```

The search runs on your computer. The answers come from a free hosted model, on Google or on Cloudflare; with keys for both, the second answers when the first fails. No chat model runs on your computer, and without a key the program says so and stops.

## Trade-offs
What was tried, what won, and what it costs. The numbers are from [the log](../docs/decisions.md) of 21 Dec 2026, on 24 practice questions a language, where "first" means the right section came first.

| Question | Tried | Won | Why | The cost |
|---|---|---|---|---|
| How to search? | Keywords alone, meaning alone with three embedding models, both together | Both, then a reranker | First for 92% in English and 88% in Georgian. Whole-word keywords alone: 67% and 42% | The slowest step of the search, about half a second |
| Which reranker? | bge-reranker-v2-m3, gte-multilingual-reranker-base | bge-reranker-v2-m3 | One question apart in English, 88% against 67% in Georgian | More than twice the time of the other |
| How to cut keywords? | Whole words, four-letter pieces | Pieces | Georgian words change their endings. Keywords alone: 71% against 42% in Georgian | 62% against 67% in English |
| What is a passage? | Whole pages, sections | Sections | About the same score with a quarter of the text for the model to read, and a citation points to one section | An answer spread over two sections needs both found |
| Where do vectors live? | | In memory | The shop is small, so comparing with every passage costs nothing you'd notice ([ADR 0011](../docs/adr/0011-search-in-memory.md)). None other was tried | A much larger shop needs a vector database |
| How to read Georgian in Latin letters? | As typed, a letter table, a letter model, a chat model | The letter model | As typed, search found the right section first for a third of the questions at best. The letter model got 94% of words right, the table 82% | A few unusual spellings are read wrongly |
| When is no model asked? | Five limits on the reranker's score | 0.003 | It stops no question the pages answer, and 3 or 4 of the 5 they don't | The rest still meet the model, which can say "I don't know" itself |

## What's next
Five models answer the same questions, and then the 195 held-back ones that no choice here was tuned on ([the plan](../README.md#whats-next)).

Its edges today:
- **A citation proves the page exists,** not that it says what the answer claims. The test set measures how often the two part ways.
- **Short English with words the shop never uses,** such as "kids skis", can be taken for Georgian in Latin letters and answered in Georgian. So can other languages.
- **One author** wrote the shop and its test questions. Real shoppers will ask differently.
- **One question at a time,** by design. Conversations are the [order agent](../agent/README.md)'s job.

## For developers
<details>
<summary><b>Commands for the tests and the measurements</b></summary>

| Command | Does |
|---|---|
| `uv run pytest -q` | The tests |
| `uv run python -m chatbot.evals.compare_search` | Compares the ways to search |
| `uv run python -m chatbot.evals.measure_answers dev --hosted <model>` | Asks a model the practice questions and prints its table |
| `uv run python -m chatbot.evals.gate` | Fails when search got worse than `evals/baseline.json` |
| `uv run python -m chatbot.evals.grading sheet test` | Writes the blind sheet of saved answers for a grader; `table` prints the grades beside the exact checks ([how](../docs/runbooks/grade-the-answers.md)) |
| `uv run label-answers` | Prints how far the labelers in `evals/labels.jsonl` agree with each other, then serves the labeling page |

</details>
