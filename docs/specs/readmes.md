# The READMEs
Status: tested live (22 Dec 2026: the four pages opened on github.com in Chrome from the pull request's branch. Every film played, and every chart and diagram was drawn in the brand's typeface with its light moving, on the dark theme; the light theme was looked at by switching the page's colour mode. No picture failed to load and no link inside a page pointed nowhere. The four films are of the public page that day, taken as a plain visitor with the models that run there. The dashboard's film was taken again on 23 Dec 2026 from its new design, with the final numbers and the scroll animations public, and once more that night after the judges' part changed. It played on github.com each time. Still to do once the repo is public, because GitHub offers neither on a private one: upload `docs/readme/social.jpg` as the preview picture, and switch on private vulnerability reports, which `SECURITY.md` points to)

## What people get
A visitor opens the repo, or one part's folder, and within a minute sees what it is, a way to try it, what was measured and when, how it is built, and which choices were made against which others. Four pages: the main one, and one each for the chatbot, the order agent, and the quality and cost layer.

## How it works
The main page, in this order: the logo, one line, one paragraph, the links. Then the recording of the live page. Then five figures as one drawn strip. Then the three parts, each with its own recording. Then the diagram, the findings, the results in full, three commands to run it, and what's next. A part's page keeps the same order for its own part.

**It reads like the engineer who built it wrote it.** The owner asked on 22 Dec 2026, twice, for pages that read like a cool project: no disclaimer, no slogan, no filler, nothing about who did or didn't judge an answer. So:

- A page opens with what the thing does and what a visitor can try. A number carries its count, its model and its date in the table or chart that has it, not in the sentence around it.
- A method has its real name where an engineer would look for it: BM25, reciprocal rank fusion, Cohen's kappa, MCP. A marketing word has no place: nothing is "robust", "seamless" or "powerful".
- No "I" and no "we". The pages say what the code does.
- The findings are short paragraphs, each with its claim as the first sentence. The full tables of what was tried stay on the parts' pages.
- The plans and the limits stand in one short section, "What's next", and nowhere else.

**Numbers are drawn, not typed.** `harness/readme-numbers` reads the saved runs and writes

- the chart of each page: `docs/readme/scores.svg` (and `scores-narrow.svg`, the same five figures two to a row, which a screen under 600 px gets), `chatbot/chart.svg`, `agent/chart.svg`, `quality/chart.svg`;
- the result tables of each page, between `<!-- numbers:<name> -->` and `<!-- /numbers -->`.

`harness/readme-numbers --check` fails when a chart or a table is not what the saved runs give, and `istack check` runs it. After a new measurement, one command brings every page up to date; the sentences around the tables are read again by hand.

| Page | Its chart | From |
|---|---|---|
| Main | Five figures: four scores and a price, each from its saved run | all of the below |
| Chatbot | Right answers by model and language | `chatbot/evals/results/<split>-scores.jsonl` |
| Order agent | Every case as a square: solved or not, by kind and language | `agent/evals/results/`, judged by the agent's own code |
| Quality and cost | Right answers against list price, each model a numbered point with its 95% range and its name in a list beside the chart | `quality/evals/results/models.json` |

The held-back questions are shown once their file exists; until then the practice ones are, and every table and chart says "practice questions" and the day of the run.

## The pictures
Every picture is the product or a drawing in its look ([the identity](../../store/brand/README.md)): night ground, snow, rock, one orange. They are the same on GitHub's light and dark pages.

| Picture | What it is | Made by |
|---|---|---|
| `docs/readme/demo.webp` | The live page: a typed question, its answer with the source, "Why this answer", then the scroll down into the test results | `harness/readme-film` |
| `chatbot/demo.webp` | A question in Georgian typed in Latin letters, answered on the live page | the same |
| `agent/demo.webp` | The refund on the live page: the question, the card, the receipt signed | the same |
| `quality/demo.webp` | The public dashboard: a wrong answer's light opened, the prices, the two finals, the judges' dots arriving, one attack | the same |
| `docs/readme/stack.svg` | How the parts fit together | `harness/readme-numbers`, from `harness/readme_diagrams.py` |
| `chatbot/flow.svg`, `agent/flow.svg`, `quality/flow.svg` | One question, one message, one model call | the same |
| The four charts | The saved runs | `harness/readme-numbers` |

- **What moves is the product, or a request.** The recordings show the real page being used. In the diagram a light, which is one conversation in this brand, travels the way a question does. Charts stand still, and the logo does not move (the owner dropped that). A visitor who asked for less motion gets the diagram at rest.
- **`harness/readme-film` records the public page** in the Chrome on the Mac with Playwright, one browser at a time, and writes each film from its frames. It shows only what a visitor gets that day. A typed question is a real one and counts against the demo's limit of 10 an hour, so a take is planned, not repeated. After the demo's model changes, the films are taken again, because "Why this answer" names the model.
- **The drawings use the brand's typeface.** Google Sans is inside each SVG, because a picture on GitHub can load nothing from outside itself.
- **Every picture has words** for a reader who can't see it, and the page reads in order without any of them.

## The repo's front
The owner asked on 22 Dec 2026 for the whole repo to look professional: pictures, badges, docs, dropdowns, the best practices of a public repo. Nothing here is a template: each piece is short, true, and in the brand's look.

- **Dropdowns.** Long details are folded with `<details>`, so a page reads in a minute: the search table, what each step does, what the agent does when things go wrong, the red team's table, the commands for developers, the folders. Results, the diagram, the three commands and the trade-offs stay open.
- **Pictures.** The main page shows each part in use, one under the other at full width, and links under its first paragraph jump to each section.
- **Docs.** The main page has a table that says which page answers which question.
- **`LICENSE`:** MIT, in the name of the GitHub account. Every page names it in its last section. Files that are not ours keep their terms, and the main page says which.
- **`CONTRIBUTING.md` and `SECURITY.md`:** what a visitor may send, how the checks run, what counts as a way round a safety rule, and how to report one in private.
- **On GitHub:** a description, the demo's link and topics, set on 22 Dec 2026. The preview picture for shared links, `docs/readme/social.jpg`, is drawn from the brand's night picture and logo; GitHub takes it only once the repo is public.

## Rules it must follow
- **No made-up numbers** (rule 8). A number in a table or chart comes from a saved run, with its date and model. A number that is only in [the log](../decisions.md) is named as such, in the sentence that has it.
- **Say exactly how far a thing got,** in product.md's words, and say what is there, not what is missing. The live chat and the order agent are "on" since 22 Dec 2026, and the pages call them that; they never call a thing "tested live" before it is. What is not there yet, such as the held-back scores, is a line in "What's next", with no date promised.
- **Measure, don't assume.** The pages report; they choose nothing. The five-model comparison is a line in the main page's "What's next" until it has run; then its table goes under Results.
- **No secrets.** A quick start names `.env.example`, never a key.
- **The look** is the brand's ([store/brand/README.md](../../store/brand/README.md#charts)): night ground, snow for the one we point at, rock for the others, ember for "look here", the count beside every number.

## Edge cases
- **A saved run is missing.** The tool stops and names the file; a page is never written with a hole in it.
- **A run a limit cut short.** A model with fewer answers than the fullest run is left out, as part 3 does, and the tool stops when the public demo's model is missing. Attacks that were never tried count as neither tried nor stopped.
- **The agent's held-back cases.** The agent's part of the tool reads one pass of the practice cases of the model `agent.evals.replay` reports, and stops when the saved run holds anything else. Reading the held-back run is a change in `harness/readme-numbers`, and the runbook says so.
- **A part's packages aren't installed.** The agent's cases are judged by the agent's own code, so the tool needs `cd agent && uv sync`; it says so and fails.
- **GitHub's dark and light pages.** The charts carry their own night ground, so they read the same on both.
- **A part copied out to its own repo** (phase 4) takes its `chart.svg` and picture with it. The tool stays here and is run before the copy.

## Settled while grilling
- **Numbers now, or after the measurement run?** Now, each named as the practice questions' and dated. The log's rule from 21 Dec ("until then no README shows a number") was the owner's way to save runs; on 22 Dec the owner asked for the READMEs to be finished with what is saved. Typing them in twice would be the risk, so they are generated.
- **Which numbers count as saved?** A file under a part's `evals/results/`. The search comparison, the agent's two-model comparison and the reuse of kept replies exist only as tables in the log. They are quoted in the trade-offs with "from the log" and their date, and in no chart or badge.
- **The agent's headline number is the backup model's.** The run the agent's own code reports is Gemini 3.1 Flash-Lite's (38 practice cases), because 3.5's free day ran out. The page says which model, and that the agent asks 3.5 first.
- **A second saved run, and a weaker one?** It gets a row. Gemma 4 26B's run of 22 Dec 2026 solved fewer cases; a page that showed only the better model would be choosing its numbers. The tool lists every file under `agent/evals/results/`.
- **Is leaving out "provisional" hiding something?** No. The word is gone; the fact is in every table's own line ("the practice questions", the date) and once in "What's next", which says these are the questions every choice was tuned on and what the held-back ones are. A reader who checks finds the same thing the page says.
- **Do limits belong under "What's next"?** They share the section and not the list: plans first, then "Its edges today". A limit nobody plans to lift is not dressed up as a plan.
- **Which licence, and in whose name?** MIT: the usual one for a portfolio, and anyone may read, run and reuse the code. The copyright line has the GitHub account's name, which is public already; a full name is the owner's to add. The owner asked for a professional repo with its best practices on 22 Dec 2026, and a repo without a licence may not be reused at all.
- **Issue templates, a code of conduct, a changelog?** No. One person's portfolio gets few issues, and a file nobody fills in is filler.
- **What stays unfolded?** What a visitor checks first: results, the diagram, the three commands, the trade-offs, the limits. A dropdown hides what is looked up, not what is judged.
- **One chart for the main page, or three?** One strip of figures side by side, and since the second version the price chart under the results. A reader of the main page wants the size of the result, and each part's page has the chart behind its score.
- **Why not the search comparison as the chatbot's chart?** It is the better story, and it is not a saved run. The measurement run saves it; then the chart can change.
- **Pages in Georgian too?** No. The reader is an engineer who reads English; the product is bilingual, and the pages show that with Georgian examples.
- **Which hard blocks does this need?** None. The tool reads files in the repo and calls no model.

### The second version (22 Dec 2026)
- **Does a moving diagram break "nothing moves to decorate"?** No. It shows a question going from the visitor through search, the gateway and a model, and a refund stopping at a person. That is what the diagram is for. It rests for a visitor who asked for less motion.
- **A drawn diagram, or Mermaid?** Drawn, on the four READMEs, one each. Mermaid on GitHub can't take the brand's colours or typeface, and it looks like every other repo. The diagrams under `docs/architecture/` stay Mermaid: those are read for their content and edited often.
- **Badges?** None. Eight badges with whole sentences in them read as clutter, and each said what the strip under them says better. The strip carries the scores, the first paragraph the languages, the last section the licence. [product.md](../product.md#at-publish-time) is changed to match.
- **Technical names, when the owner asked for no jargon?** Yes, for a method's own name. The reader is an engineer who searches the page for "BM25" and "MCP". What the owner turned down is copy that could be on any product's page, and that is gone.
- **"I built"?** No voice of a person at all. The pages say what the code does and what was measured, so nothing on them is a claim about who typed what.
- **A GIF, or an animated WebP?** Measured on the same frames, in [the log](../decisions.md). WebP won.
- **Record the public page, or a copy on the Mac?** The public page. A copy would need the search models on the Mac, and a picture of the live page can't show more than a visitor gets.
- **How much may the main page weigh?** Under 10 MB for everything it loads, the first recording under 4.5 MB. More than that and the page opens slowly on a phone.
- **Night pictures on GitHub's light page?** Yes, as before: the product is night, and a recording can't change its ground. Each has a small corner radius so it sits on either page.
- **The trade-offs as a table?** On the parts' pages, where they are looked up. On the main page a table with five columns breaks into narrow cells; six findings as short paragraphs read better and say the same.
- **Numbers that the model comparison will change.** They stay inside the markers and the charts. A sentence outside them names no model's score, so one run of `harness/readme-numbers` after the comparison is enough, and the sentences are read once more by hand.
- **Which hard blocks does this need?** None new. The recorder opens the public page as a visitor does, and its typed questions stay inside the demo's own limits.

## Done when
On github.com, in a real browser, each of the four pages shows its recordings moving, its chart and its diagram in the brand's typeface, on the light and the dark theme and at a phone's width, every link opens, and `harness/readme-numbers --check` passes in `istack check`.
