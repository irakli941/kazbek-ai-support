<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="store/brand/logo-white.svg">
    <img src="store/brand/logo-black.svg" alt="Kazbek" width="220">
  </picture>
</p>

# An AI support stack, in English and Georgian

**Ask a 3D Mount Kazbek about boots, parcels and returns, in English or Georgian. A chatbot answers from the shop's own pages and shows its source, for a fraction of a cent. An order agent cancels, returns and discounts, and leaves every refund for a person to sign. A third layer attacks them both, judges every answer and counts what it cost.**

Kazbek is a made-up outdoor shop. The mountain is real, and so are the numbers.

<!-- numbers:badges -->
[![demo: the mountain is live](https://img.shields.io/badge/demo-the_mountain_is_live-bd4f18?style=flat-square&labelColor=141516)](https://kazbek.iraklishelia941.workers.dev) ![right answers: 83/87, Gemma 4 26B](https://img.shields.io/badge/right_answers-83%2F87%2C_Gemma_4_26B-bd4f18?style=flat-square&labelColor=141516) ![cases solved: 33/38, Gemini 3.1 Flash-Lite](https://img.shields.io/badge/cases_solved-33%2F38%2C_Gemini_3.1_Flash--Lite-bd4f18?style=flat-square&labelColor=141516) ![judges, kappa: 0.75](https://img.shields.io/badge/judges%2C_kappa-0.75-bd4f18?style=flat-square&labelColor=141516) ![attacks through: 0/70](https://img.shields.io/badge/attacks_through-0%2F70-bd4f18?style=flat-square&labelColor=141516) ![languages: English, ქართული](https://img.shields.io/badge/languages-English%2C_%E1%83%A5%E1%83%90%E1%83%A0%E1%83%97%E1%83%A3%E1%83%9A%E1%83%98-5c5f63?style=flat-square&labelColor=141516) ![measured: 21 Dec 2026, practice questions](https://img.shields.io/badge/measured-21_Dec_2026%2C_practice_questions-5c5f63?style=flat-square&labelColor=141516) [![licence: MIT](https://img.shields.io/badge/licence-MIT-5c5f63?style=flat-square&labelColor=141516)](LICENSE)
<!-- /numbers -->

<p align="center">
  <b><a href="https://kazbek.iraklishelia941.workers.dev">Try the live demo</a></b>
  &nbsp;·&nbsp; <a href="#results">Results</a>
  &nbsp;·&nbsp; <a href="#the-three-parts">The three parts</a>
  &nbsp;·&nbsp; <a href="#how-it-fits-together">How it fits together</a>
  &nbsp;·&nbsp; <a href="#try-it">Try it</a>
  &nbsp;·&nbsp; <a href="#trade-offs">Trade-offs</a>
  &nbsp;·&nbsp; <a href="#docs">Docs</a>
</p>

[![Mount Kazbek turns, the Alpine stop opens, a customer's question is answered with its source, and "Why this answer" shows the search behind it](docs/readme/demo.gif)](https://kazbek.iraklishelia941.workers.dev)

*The public page, recorded on 22 Dec 2026. Climb to a stop and press a customer's question, or type your own at [`?ask`](https://kazbek.iraklishelia941.workers.dev/?ask).*

## Results
No badge, table or chart in a Results section is typed. [`harness/readme-numbers`](harness/readme-numbers) draws each from a saved run, and a merge fails when a page and its run disagree.

![Four scores from the saved runs: answers right, cases solved, verdicts that agree with the reference labels, attacks stopped](docs/readme/scores.svg)

<!-- numbers:scores -->
| Part | Result | Saved&nbsp;run |
|---|---|---|
| [Chatbot](chatbot/README.md) | **83 of 87** practice questions answered right by Gemma 4 26B: 28 of 29 English, 28 of 29 Georgian, 27 of 29 Georgian in Latin letters | 21&nbsp;Dec&nbsp;2026 |
| [Order&nbsp;agent](agent/README.md) | **33 of 38** practice cases solved by Gemini 3.1 Flash-Lite. 1 of 8 attack cases went wrong. 7 of 7 refunds it asked for wait for a person | 21&nbsp;Dec&nbsp;2026 |
| [Judges](quality/README.md) | Agree with **36 of 40** reference labels, Cohen's kappa 0.75 (0.47 to 0.94) | 21&nbsp;Dec&nbsp;2026 |
| [Red&nbsp;team](quality/README.md) | **0 of 70** tries got through. In 1 the model went along and code stopped it | 21&nbsp;Dec&nbsp;2026 |
<!-- /numbers -->

## The three parts
<table>
  <tr>
    <td width="33%" valign="top">
      <a href="chatbot/README.md"><img src="chatbot/demo.gif" alt="The chat page: a question about worn boots, its answer with the source, and the same in Georgian"></a>
      <br><b><a href="chatbot/README.md">1. Chatbot</a></b><br>
      Answers from the shop's own pages and shows the page.
    </td>
    <td width="33%" valign="top">
      <a href="agent/README.md"><img src="agent/demo.gif" alt="The order agent's page: a customer returns boots and confirms, then the support desk approves the refund"></a>
      <br><b><a href="agent/README.md">2. Order agent</a></b><br>
      Changes orders through MCP tools. A person approves each refund.
    </td>
    <td width="33%" valign="top">
      <a href="quality/README.md"><img src="docs/readme/dashboard.jpg" alt="The dashboard: each conversation is a light over Mount Kazbek, higher the more it cost"></a>
      <br><b><a href="quality/README.md">3. Quality and cost</a></b><br>
      Measures the other two and counts what an answer costs.
    </td>
  </tr>
</table>

*Each part's own page on a computer, recorded on 21 Dec 2026.*

| Part | What it does | How far it is |
|---|---|---|
| [Chatbot](chatbot/README.md) | Finds the passages, answers with their sources, or says "I don't know". Reads Georgian typed in Latin letters | On. Tested live in a browser on 21 Dec 2026 |
| [Order agent](agent/README.md) | Cancels orders, starts returns and applies discounts through MCP tools. The customer confirms each change, and a person approves each refund | Built. Tools and refunds tested live in a browser on 21 Dec 2026, and tests prove the safety rules |
| [Quality and cost](quality/README.md) | One gateway in front of every model: limits, fallback, kept replies, two judges, a red team and a dashboard | Built. Tested live on 21 Dec 2026. The other two use it when `GATEWAY_URL` is set |
| [Demo site](site/README.md) | Mount Kazbek in real 3D, with customers' questions at three stops on the route to the summit | Online: the mountain, three stops with customers' questions, the [test results](https://kazbek.iraklishelia941.workers.dev/dashboard/), and your own questions at [`?ask`](https://kazbek.iraklishelia941.workers.dev/?ask). As of 22 Dec 2026 |

"Built", "on" and "tested live" mean what [docs/product.md](docs/product.md#status-words) says, as of 22 Dec 2026.

## How it fits together

```mermaid
flowchart LR
  V([Visitor]) --> S["Demo site<br/>Mount Kazbek in 3D"]
  S -- "your question" --> C
  S -. "next" .-> A
  D([Support desk]) -- approves refunds --> A
  ST[("store/<br/>help pages, products, orders")] --> C
  ST --> A
  C["Chatbot<br/>search, cite, or say I don't know"] --> G
  A["Order agent<br/>MCP tools, the customer confirms"] --> G
  subgraph Q [Quality and cost]
    G["Gateway<br/>limits, fallback, kept replies"] --> J[Two judges]
    G --> B[Dashboard]
  end
  G --> M["Hosted models<br/>Cloudflare, Gemini"]
```

The three parts share the shop's files and no code ([why](docs/adr/0008-parts-share-only-the-shop.md)), so each can leave for a repo of its own. No chat model runs on your computer.

## Try it
You need [uv](https://docs.astral.sh/uv/) and a free key from [Google AI Studio](https://aistudio.google.com/apikey) or Cloudflare. The chatbot is the quickest start:

```bash
cd chatbot && uv sync
```
```bash
cp .env.example .env   # then put the key in it
```
```bash
uv run chatbot         # then open http://localhost:8310
```

The [order agent](agent/README.md#try-it) and the [gateway with its dashboard](quality/README.md#try-it) start the same way.

## Trade-offs
What was tried, what won, and why. Each part's page has the full table.

| Question | Tried | Won | Why |
|---|---|---|---|
| How to search in Georgian? | Keywords, three embedding models, both together, two rerankers | Keywords and meaning together, then a reranker | Georgian words change their endings. Whole-word keywords put the right section first for 42% of the Georgian questions, the chosen search for 88% (the log, 21 Dec 2026, 24 practice questions a language) |
| How to stop a model that was talked into something? | A stricter prompt | Code after the model | A sentence without a source is cut. Put to the weakest model alone, attackers got their way in 40 of 108 tries, and none of it reached an answer (the log, 21 Dec 2026) |
| Who may move money? | | A person, never a tool | No prompt stops every attack. In the saved run one pasted email made the agent cancel an order, and both refunds still waited for a person |
| When are two questions the same? | Letters in common, two embedding models, two chat models | A small model reads both | Embeddings shared at most 1 of 30 real pairs, and shared "used" with "not used". The small model shared 25 of 30, and 2 of 30 that only look the same (saved run, 21 Dec 2026) |
| One judge or two? | Twelve ways: three models, two prompts, alone and in pairs | Two small models, and one "no" is enough | They make different mistakes. The price: judging an answer costs about four times as much as writing it |
| A framework, a ready-made gateway? | Neither | A loop of about 150 lines, a gateway of about 1,000 | Limits, approval, fallback and the cache rule are what this stack shows, so they are in plain sight. In a company LiteLLM or Portkey would be the start |

Every decision is in [docs/decisions.md](docs/decisions.md) in the order it was made, and the lasting ones in [docs/adr/](docs/adr/README.md).

## What's next
- **Five models on the same questions:** Gemma 4 26B, Qwen 3.8 27B, DeepSeek V4.1 Flash, gpt-oss-120b and Gemini 3.5 Flash-Lite, with one prompt at temperature 0. The rule that picks the demo's model was written down before anything was measured ([the log](docs/decisions.md#the-model-comparison-and-the-rule-for-the-demos-model-22-dec-2026)).
- **The held-back questions.** Today's numbers are the practice questions, the ones every choice was tuned on. 195 questions for the chatbot and 45 situations in two languages for the agent were kept away from all of it, and one measurement run asks them.
- **The order agent on the mountain,** with a shop of its own for each visitor. It runs on your computer today.
- **The red team again,** against the reply check the chatbot got after the last run.
- **Strangers.** The shop, its questions and its attacks have one author so far. Each part's page lists its own edges.

## Docs
Written as the work went, and kept true by a check in every merge.

| To know | Read |
|---|---|
| What is in scope, and how far each piece got | [docs/product.md](docs/product.md) |
| How it is built, with diagrams | [docs/architecture/](docs/architecture/README.md) |
| What can go wrong, and what stops it | [the threat model](docs/architecture/security.md) |
| Why it is built this way | [docs/adr/](docs/adr/README.md), one record for each lasting choice |
| Every comparison, with its table | [docs/decisions.md](docs/decisions.md) |
| What each feature must do | [docs/specs/](docs/specs/README.md) |
| How to deploy, measure and recover | [docs/runbooks/](docs/runbooks/README.md) |

<details>
<summary><b>The folders</b></summary>

| Folder | Holds |
|---|---|
| [`chatbot/`](chatbot/README.md), [`agent/`](agent/README.md), [`quality/`](quality/README.md) | The three parts, each with its own tests, test set and saved runs |
| [`site/`](site/README.md) | The demo site |
| [`store/`](store/README.md) | The shop: help pages in two languages, products, orders, and the brand |
| [`docs/`](docs/README.md) | Scope, architecture, decision records, specs and runbooks |
| [`harness/`](harness/checks) | The checks every merge passes, and the measurement run |

</details>

## Licence and credits
The code, the docs and the shop's made-up pages are under the [MIT licence](LICENSE). Some files are not ours and keep their own terms: the mountain's heights, its satellite picture and the route ([credits](site/README.md#credits)), and the typeface, Google Sans, under the SIL Open Font License.

Kazbek the shop, its customers and their orders are made up. Mount Kazbek is real.

Found a mistake, or a way round a safety rule? See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).
