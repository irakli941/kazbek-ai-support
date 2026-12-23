# Architecture

How the system works today, in plain words. It follows a slim [arc42](https://arc42.org); draw diagrams in Mermaid at [C4](https://c4model.com) levels: the whole system, then its programs, then the parts of one program. Threats are in [security.md](security.md), reasons in the [decision records](../adr/README.md).

Checked against `main`: not yet. (The `docs-checkup` skill keeps this line: date and last merge.)

Fill each section in the merge that first makes it true. An empty section means nothing is there yet.

## 1. Context
An AI support stack for a fictional shop ([product.md](../product.md)). All of it runs on one computer. The demo site, the chat and the order agent also run online, as three Cloudflare Workers. With a key, a part talks to one outside service: the Gemini API ([platforms/gemini.md](../platforms/gemini.md)) or Cloudflare Workers AI ([platforms/cloudflare-workers-ai.md](../platforms/cloudflare-workers-ai.md)). The question and the matching help-page passages go there. Without a key the programs say so and stop: no chat model runs on the computer.

## 2. Building blocks
The programs that run and the parts inside them. Background jobs: name, what starts it, what happens when it fails.

| Part | Job | Changing it also touches |
|---|---|---|
| `store/` | The shop: help pages in two languages, products, reviews, customers, orders and discount codes. Plain files, read by every part, changed by none ([ADR 0008](../adr/0008-parts-share-only-the-shop.md)) | Every part's test set: a changed fact changes the right answer |
| `chatbot/` web | The chat page and one address, `POST /api/ask`, which tells the answer and how it came about. Holds the public demo's limits | The page's words exist in two languages, in `words.js` |
| `chatbot/` services | Finds passages, asks a model, falls back to the next one. `Settings` reads every setting, `ChatModel` speaks to any OpenAI-style server | A new search model or prompt needs the test set run again, and the gate's baseline saved |
| `chatbot/` core | Passages, BM25, merging of rankings, Georgian in Latin letters, the prompt, the check on each reply, the limits. No network, no files | |
| `chatbot/live/` | The live chat: the Cloudflare Worker `kazbek-chat`, with no address of its own ([spec](../specs/live-chat.md), [runbook](../runbooks/deploy-the-chat.md)). It runs copies of `core/` and of the services it needs; `services/pack_live.py` makes them | A changed help page or product needs its vectors made again, which the same script does |
| `chatbot/` evals | The test set, the comparisons, the saved results, and the gate `istack check` runs | |
| `quality/` | Part 3. The gateway (`/v1/`, port 8330) and the dashboard that reads from it, in one program. `core/routes.py` is the table of models, limits and caches. The judges run in the background of the same program and are lost when it stops | Its prices and model names: `core/catalog.py`. A changed judge or prompt needs the 40 labels run again |
| `agent/` | Part 2. A chat page, the agent's loop, a research sub-agent, and two MCP tool servers: `orders` for one customer, started for each message, and `library` for reading, started only for a research question. One database file for each visit | `agent/evals/`: new instructions or tools need a new measurement, and the check says so |
| `agent/live/` | The live order agent: the Cloudflare Worker `kazbek-agent`, with no address of its own. One Durable Object for each visit runs the agent's own page and tools on its own copy of the shop for a day; one more counts the limits and the day's spend ([spec](../specs/live-agent.md), [runbook](../runbooks/deploy-the-agent.md)). `agent/src/agent/live.py` decides, and `python -m agent.live` copies the agent in | The host starts and stops a page around every request, so the page there has no start and stop of its own |
| `site/` | The demo site: one page that draws Mount Kazbek in 3D from files made beforehand, in TypeScript and three.js ([ADR 0014](../adr/0014-the-demo-site-is-typescript-and-three-js.md)). It reaches the chatbot over HTTP under its own address, `/api/chatbot/`, which the dev server passes on to port 8310; and the order agent the same way under `/api/agent/`, port 8320. Online, the site's Worker `site/worker.ts` hands `/api/chatbot/ask` to `kazbek-chat` and `/api/agent/*` to `kazbek-agent`, once each is bound, and answers `/api/live`, the day's counts and lights from both, at most once a minute ([live-numbers](../specs/live-numbers.md)). It counts each visitor's requests first ([request-limit](../specs/request-limit.md)). No part knows about the site. What the public page does live is switched in `site/src/core/switches.ts`; `?ask` also asks the chatbot the stops' questions, for testing | `site/public/still.jpg` is a picture of the finished view and `opening-*.webp` are of the first one: take them again when the look changes ([how](../../site/README.md)). The mountain's files are made by `site/tools/bake_terrain.py` and the route by `bake_route.py`, never edited |
| `harness/readme-numbers` | Draws each README's result tables, charts and diagrams from the saved runs, and with `--check` fails when a page and its run disagree ([spec](../specs/readmes.md)). It reads files and asks no model. The agent's cases are judged by the agent's own code. The look is `harness/readme_look.py`, the diagrams are tables in `harness/readme_diagrams.py` | A saved run that changes its shape, and the agent's results table, whose two summary lines it reads. A step that changes in a part: its diagram |
| `harness/app`, `harness/try` | Run the whole app on this computer and try its features in Chrome, with made-up customers, for the `verify` skill. No check runs them: they ask real models | The pages' own names for their buttons and cards, each part's port and its environment settings. A page that changes breaks its journey |
| `harness/readme-film` | Records the READMEs' films from the public page in the Chrome on the Mac, as a plain visitor. No check runs it | The page's own names for its buttons and cards: a film stops and says what the page shows. The demo's model: "Why this answer" names it, so the films are taken again |
| `harness/overnight` | The measurement run: the steps of `harness/overnight.toml`, one model each, one after another through `harness/heavy`. A step a limit stopped ends with 75 and is carried on at the next start ([ADR 0017](../adr/0017-an-eval-step-asks-one-model.md), [runbook](../runbooks/run-the-measurement.md)). Its notes and logs are in `.cache/overnight/` | A new eval runner needs a step in the plan, and the two exit codes |
| `harness/merge` | Merges a branch into this Mac's `main`: the page's rules, then `istack check`, then exactly what passed ([ADR 0020](../adr/0020-one-repo-on-github.md)) | It reads `harness/checks` and the summary `istack check` prints, so a new istack can break it: `harness/selftest` tries it with a stand-in |
| `harness/publish` | Makes the public repo's copy of `main`: committed files only, without the workshop-only pages and lines, checked for private details, dead links and keys. With `--check` it pushes nothing, and every merge runs that. Claude runs it after a merge that visitors should see ([ADR 0018](../adr/0018-the-public-repo-is-a-copy-without-history.md), [runbook](../runbooks/publish-the-public-copy.md)) | A page that links a pull request, and a new workshop-only page that isn't in its `LEFT_OUT` list. The public repo `irakli941/kazbek-ai-support` is behind `main` until the next publish |

The last column names what breaks first, in the code and outside it: a webhook address registered elsewhere, a scheduled job, another repo. Nothing in the code points at those, so they are written here or found out the hard way.

Whatever the language, the code keeps three layers apart, and lint rules hold them there ([ADR 0003](../adr/0003-guardrails-as-checks.md)):

| Layer | Holds | Folder |
|---|---|---|
| Core | The logic. Knows nothing about screens. | `<part>/src/<part>/core/` |
| Services | The only code that calls outside services. Checks each answer before returning it. | `<part>/src/<part>/services/` |
| Screens | What people see. | `<part>/src/<part>/web/` |

In `site/` the three folders are `site/src/core/`, `site/src/services/` and `site/src/web/`.

## 3. Runtime scenarios
**A question to the chatbot.** Nothing is stored, so a retry is simply a new question.

```mermaid
flowchart TD
  Q[Question] --> L{Georgian in Latin letters?}
  L -- yes --> C[Turn into Georgian letters] --> S
  L -- no --> S[Keyword search and meaning search]
  S --> F[Merge the two rankings, best 5]
  F --> T{Is any page close enough in meaning?}
  T -- no --> U["I don't know. No model is asked"]
  T -- yes --> M[Hosted model, or the other host's when it fails]
  M --> K{Does it cite a passage it was given?}
  K -- no --> U
  K -- yes --> A[Answer with its sources]
```

When every model fails, the page says so and offers to try again. It never says "I don't know" for a failure.

The same question can come with one found passage to leave out ([chatbot-why.md](../specs/chatbot-why.md)). It takes the same way, limits included. After the best 5 are chosen that passage is dropped, and none moves up into its place.

**A return in part 2,** from the first message to the money:

```mermaid
sequenceDiagram
  actor C as Customer
  participant P as Page
  participant A as Agent
  participant O as Orders server (MCP)
  actor D as Support desk
  C->>P: "The boots are too small"
  P->>A: saved first, then worked on
  A->>O: list_orders, check_return
  A->>O: start_return
  O-->>A: asks: "Return NO-1001, $179 back?"
  A-->>C: a card with exactly that question
  C->>P: Confirm
  A->>O: the same call, same key, with the yes
  O->>O: return saved, refund waits
  A-->>C: "It waits for approval"
  D->>P: Approve
  P->>P: paid once, and the chat says so
```

- A tool that crashes or hangs is tried twice more with the same key, so nothing happens twice.
- When the answer to a change gets lost, the repeated call gets the saved answer back. "Try again" shows an open card again and never counts as a yes.
- A model that fails hands over to the next one in the middle of the message. If none answers, the message is marked failed and the page offers to try again.
- If the program stops half-way, the message is marked failed at the next start.

**A question through the gateway** ([ADR 0013](../adr/0013-one-gateway-in-front-of-the-models.md)). A part uses it when `GATEWAY_URL` is set, and talks to its models itself when not.

```mermaid
sequenceDiagram
  participant P as Chatbot or agent
  participant G as Gateway
  participant M as Models, in the route's order
  participant J as Two judges
  P->>G: route, language, conversation, messages
  G->>G: trace row, cache, tokens set aside in the limit
  G->>M: the first one that isn't resting
  M-->>G: busy, down or empty: the next one, and a row with the reason
  G-->>P: reply, tokens, list price
  P->>G: what the person saw, and its sources
  G->>J: does the text back every claim?
  J-->>G: one "no" is enough
```

## 4. Data
The chatbot keeps no questions and no answers. For the demo's limits it holds hashed visitor addresses in memory for up to a day, and they are gone when it stops. Vectors of the shop's pages are cached in `chatbot/.cache/` and can be deleted at any time. Test runs save the test set's questions and the models' answers in `chatbot/evals/results/`.

The demo site keeps nothing but the language of the last visit, in the visitor's own browser. Its mountain and the route on it are five files in `site/public/terrain/`, made once from open map data ([platforms/map-data.md](../platforms/map-data.md)); the page loads only those, so a visit reaches no map service. `site/public/dashboard/` is part 3's dashboard as files with the saved runs, written by `quality.web.export` and kept in git ([spec](../specs/public-dashboard.md)).

Part 2 keeps one SQLite file for each visit in `agent/.cache/visits/`: orders, returns, refunds, tickets, chats and the log. It starts as a copy of `store/`. Chats hold what the visitor typed. The models and the log get marks instead of personal data. A file is deleted 90 days after its last use (`KEEP_DAYS`), as the shop's privacy page promises. Old files are looked for when a new visit starts, so on a computer where nobody opens the page they stay longer.

Part 3 keeps one SQLite file, `traces.db` in `quality/.cache/`: for each request the time, route, language, model, tokens, price, and a hash of the conversation's name, and for each answer its verdict. No text. Kept replies and answers waiting for a judge are in memory only.

## 5. Deployment
The demo site's page is online as a Cloudflare Worker named `kazbek`, files only: https://kazbek.iraklishelia941.workers.dev. It is published by hand ([deploy-the-site.md](../runbooks/deploy-the-site.md), [ADR 0016](../adr/0016-the-demo-site-is-a-cloudflare-worker.md)). `site/public/_headers` holds its content policy and keeps it out of search engines.

The three programs are not deployed. Each is started from its folder on the reader's computer.

## 6. Quality and risks
- **Hosted model down, slow (12 seconds on Cloudflare, 20 on Google) or over its limit:** the other host's model answers when there is a key for it, and the page names it. Otherwise the page shows an error with a way to try again.
- **Gateway off:** a part that is set to use it can't answer. The page says so and offers to try again.
- **Judges can be wrong:** they caught 119 of 150 answers with one fact changed, but 4 of 30 where a "yes" became a "no" or back, and marked 45 of 839 good answers wrongly. The dashboard has a section on it ([spec](../specs/quality-judges.md)).
- **Search needs Cloudflare** for the question's vector. When it doesn't answer, the page shows an error with a way to try again.

## 7. Glossary
| Word | Means |
|---|---|
| shop, store | Kazbek, the fictional company. Its files are in `store/` |
| part | One of the three programs: `chatbot/`, `agent/`, `quality/` |
| page, section | One help page is one file. A section is one `##` heading in it, named `page#section`, such as `returns#window` |
| visit | One browser's own copy of the shop in part 2, with its chats and its desk. "Start over" begins a new one |
| card | The question the customer answers before anything changes |
| the mountain | Mount Kazbek as the demo site draws it. Its files are "baked": worked out once by a script, then only loaded |
| hosted, local | A model behind a key, from Google or Cloudflare, and the model that runs on the Mac |
| gateway | The program in `quality/` that asks the models for the other two parts, when `GATEWAY_URL` points them at it |
| route | What a part names where it used to name a model: `chatbot`, `agent`, `judge`. The gateway's table says which models a route asks, in which order, and how much a day |
| kept reply | A reply the gateway has in memory for a day. "Exact" for the same request again, "near-same" for the same question in other words |
| judge | One of the two small models that read an answer beside its sources and say whether they back it. One "no" is enough |
| outcome | What a person saw at the end of one question, told to the gateway by the part that showed it |
| dev, test questions | Dev ones are for tuning. Test ones are only for the numbers we report |
