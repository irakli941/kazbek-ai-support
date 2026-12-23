# Chatbot

Part 1 of [the Kazbek support stack](../README.md). It answers a shop's customers from the shop's own help pages, in English, in Georgian, and in Georgian typed on a Latin keyboard. Every sentence of an answer cites a passage. When the pages don't say, the answer is "I don't know."

**[Ask it on the live demo](https://kazbek.iraklishelia941.workers.dev)**, or run it in [three commands](#run-it).

<a href="https://kazbek.iraklishelia941.workers.dev"><img src="demo.webp" width="100%" alt="A visitor types &quot;ra girs mitana tbilisshi?&quot;, Georgian in Latin letters. The answer comes back in Georgian with two sources, and &quot;Why this answer&quot; shows the question as it was searched, in Georgian letters, with the five passages and their scores"></a>

<p align="center"><sub>The public page on 22 Dec 2026. The question is "what does delivery in Tbilisi cost?", typed the way Georgians type on a Latin keyboard.</sub></p>

## Results

**English hides the difference between models.** On the held-back questions the best three get 64 or 65 of 65 right in English. In Georgian typed in Latin letters they spread from 63 down to 55.

The chat runs Inkling 2 Small, and it was close. It is 5 answers ahead of DeepSeek V4.1 Flash on 130 Georgian questions, slower, and nearly twice the price. The rule was written before the run: the most right in Georgian, with 95 of 100 answers inside 8 seconds. Inkling meets it on all 255 timed answers and misses it by 0.6 seconds on a smaller run of 60, where DeepSeek would have won. Which of the two runs to trust was settled after seeing both ([the log](../docs/decisions.md#the-result-inkling-2-small-for-the-chat-deepseek-v41-flash-for-the-order-agent-22-dec-2026)).

<img src="chart.svg" width="100%" alt="Right answers of each model in English, in Georgian and in Georgian typed in Latin letters">

<!-- numbers:answers -->
| Model | Right answers | English | Georgian | Georgian in Latin letters | Time, p50 / p95 | 1,000 answers, list price |
|---|---|---|---|---|---|---|
| **Inkling 2 Small**, the public demo's | **190&nbsp;of&nbsp;195** | 64&nbsp;of&nbsp;65 | 63&nbsp;of&nbsp;65 | 63&nbsp;of&nbsp;65 | 2.0 / 4.9 s | $0.55 |
| DeepSeek V4.1 Flash | 186&nbsp;of&nbsp;195 | 65&nbsp;of&nbsp;65 | 63&nbsp;of&nbsp;65 | 58&nbsp;of&nbsp;65 | 1.2 / 2.2 s | $0.30 |
| Gemma 4 26B | 180&nbsp;of&nbsp;195 | 64&nbsp;of&nbsp;65 | 61&nbsp;of&nbsp;65 | 55&nbsp;of&nbsp;65 | 1.4 / 4.6 s | $0.07 |

*The held-back questions, one run for each model, 22 Dec 2026.*
<!-- /numbers -->

Every answer was graded without its model's name. It is right when it answers the question and the shop's pages say so, or when it says "I don't know" to a question they don't cover. A check in code stands beside the grades, so anyone can run it again.

<details>
<summary><b>Search alone, before any model is asked</b></summary>

<!-- numbers:search -->
|  | English | Georgian | Georgian in Latin letters |
|---|---|---|---|
| The right section comes first | 26&nbsp;of&nbsp;30 | 24&nbsp;of&nbsp;30 | 23&nbsp;of&nbsp;30 |
| It is among the first five | 29&nbsp;of&nbsp;30 | 29&nbsp;of&nbsp;30 | 28&nbsp;of&nbsp;30 |
| Mean reciprocal rank | 0.91 | 0.87 | 0.84 |

*The live chat's own search on the practice questions the pages can answer, saved 22 Dec 2026.*
<!-- /numbers -->

</details>

## How it works

<img src="flow.svg" width="100%" alt="A diagram of one question. It is put into Georgian letters if it was typed in Latin ones, searched by keywords and by meaning, and the two rankings are merged. A hosted model is asked only if the nearest passage is close enough. Code then cuts every sentence without a source. A question the pages can't answer ends as I don't know">

1. **Transliterate.** Georgian typed in Latin letters is spotted and put back into Georgian letters. One Latin letter can stand for two Georgian ones and everyone spells a little differently, so a character model trained on the shop's own pages picks the likeliest reading.
2. **Search twice.** BM25 over four-character pieces, and bge-m3 embeddings compared in memory.
3. **Fuse.** Reciprocal rank fusion merges the two rankings and keeps five passages. There is no reranker ([why](#trade-offs)).
4. **Decide whether to ask at all.** When the nearest passage has a cosine similarity under 0.4, no model is called and the answer is "I don't know."
5. **Ask a hosted model** for an answer that cites its passages by number. When the first host fails, the other one answers.
6. **Check the reply in code.** A sentence that cites nothing it was given is cut. When none is left, the answer is "I don't know," whatever the model wrote ([what that check misses](../docs/architecture/security.md#known-gaps)).

<details>
<summary><b>What else it does</b></summary>

- **"Why this answer" opens under every reply.** It shows the query as searched, the five passages with their scores, the ones cited, and the model's time, tokens and cost. Take a cited passage out and the question is asked again without it, with both answers side by side.
- **One search everywhere.** A local run, the evals and the demo on Cloudflare use the same search and the same hosted embedder, so the numbers above are the demo's.
- **A failure is not "I don't know."** When no model answers, the page says so and offers to try again.
- **It can ask through [part 3](../quality/README.md).** With `GATEWAY_URL` set, the gateway picks the model, keeps to a daily budget, reuses replies, and has two judges read each answer.
- **Limits for a public demo are built in.** A limit per visitor and a cap per day bound the spend, and the page tells the visitor when to come back.

</details>

## Run it

You need [uv](https://docs.astral.sh/uv/) and a free Workers AI token and account id from [Cloudflare](https://dash.cloudflare.com). No model runs on your machine, and the install is 124 MB.

```bash
cd chatbot && uv sync
cp .env.example .env   # then put the token and the account id in it
uv run chatbot         # then open http://localhost:8310
```

Cloudflare's models search and answer, inside its free daily allowance. With a free Gemini key as well, Google's model answers first and Cloudflare's when that fails. Without Cloudflare's key the program says what is missing and stops.

## Trade-offs

What was tried, what won, and what it costs. The numbers are from [the log](../docs/decisions.md) of 21 Dec 2026, on 24 practice questions a language, where "first" means the right section came first.

| Question | Tried | Won | Why | The cost |
|---|---|---|---|---|
| How to search? | Keywords alone, meaning alone with three embedding models, both together | Both together | Whole-word keywords alone found the right section first for 67% in English and 42% in Georgian. The table above has today's numbers | The question goes to Cloudflare to be searched |
| A reranker at the end? | None, one on the computer, the one Cloudflare hosts | None | The one on the computer was best, first for 90% in Georgian against 80%, but the live site can't run it. The hosted one brought Georgian down to 57% (22 Dec 2026, 30 questions a group) | The right section is first less often than it could be |
| How to cut keywords? | Whole words, four-letter pieces | Pieces | Georgian words change their endings. Keywords alone: 71% against 42% in Georgian | 62% against 67% in English |
| What is a passage? | Whole pages, sections | Sections | About the same score with a quarter of the text for the model to read, and a citation points to one section | An answer spread over two sections needs both found |
| Where do vectors live? | | In memory | The shop is small, so comparing with every passage costs nothing you'd notice ([ADR 0011](../docs/adr/0011-search-in-memory.md)). None other was tried | A much larger shop needs a vector database |
| How to read Georgian in Latin letters? | As typed, a letter table, a letter model, a chat model | The letter model | As typed, search found the right section first for a third of the questions at best. The letter model got 94% of words right, the table 82% | A few unusual spellings are read wrongly |
| When is no model asked? | A limit on how near the closest page is in meaning | 0.4 | No practice question with an answer is under it | Most questions without an answer still meet the model, which can say "I don't know" itself |

## What's next

Held-back numbers for the search. The models are measured on the 195 questions no choice was tuned on; the search table above is still the practice set.

Known limits:

- A citation proves the page exists, not that it says what the answer claims. The test set measures how often the two part ways.
- Short English with words the shop never uses, such as "kids skis", can be taken for Georgian in Latin letters and answered in Georgian. So can other languages.
- The shop and its test questions have one author. Real shoppers will ask differently.
- One question at a time, by design. Conversations are the [order agent](../agent/README.md)'s job.

## For developers

<details>
<summary><b>Commands for the tests and the measurements</b></summary>

| Command | Does |
|---|---|
| `uv run pytest -q` | The tests |
| `uv run python -m chatbot.evals.compare_live` | Compares the ways to search |
| `uv run python -m chatbot.evals.measure_answers dev --hosted <model>` | Asks a model the practice questions and prints its table |
| `uv run python -m chatbot.evals.safety test --hosted <model>` | Asks questions about danger, and counts the answers that call something safe on their own |
| `uv run python -m chatbot.evals.gate` | Fails when search got worse than `evals/baseline.json` |
| `uv run python -m chatbot.evals.grading sheet test` | Writes the blind sheet of saved answers to grade; `table` prints the grades beside the exact checks ([how](../docs/runbooks/grade-the-answers.md)) |
| `uv run label-answers` | Prints how far the two passes of labels agree, then serves the labeling page |

</details>
