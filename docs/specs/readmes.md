# The READMEs
Status: tested live (22 Dec 2026: the four pages opened on github.com in Chrome from the pull request's branch. Every picture, badge and chart loaded and every Mermaid diagram was drawn, on the dark theme; the light theme was looked at by switching the page's colour mode, which does not redraw the diagrams. Relative links and anchors were checked by a script, and the two demo links answered. The repo's front was looked at the same way the same day, with every dropdown opened. Still to do once the repo is public, because GitHub offers neither on a private one: upload `docs/readme/social.jpg` as the preview picture, and switch on private vulnerability reports, which `SECURITY.md` points to)

## What people get
A hiring manager opens the repo, or one part's folder, and within a minute sees what it is, a way to try it, what was measured and when, how it is built, and which choices were made against which others. Four pages: the main one, and one each for the chatbot, the order agent, and the quality and cost layer.

## How it works
Each page has the order [product.md](../product.md#at-publish-time) asks for: one line and badges, the live demo's link and a picture of it, the results with their dates and one chart, the diagram, three commands to run it, the trade-offs, and what's next.

**It reads like a project worth trying, not like a disclaimer.** The owner asked on 22 Dec 2026 for pages that read like a cool project and not like a disclaimer, without details such as who did or didn't judge an answer. So each page opens with what a visitor can do and see, a number carries its date and the name of its questions and no hedging word, and the plans and the limits stand in one short section, "What's next", and nowhere else.

**Numbers are drawn, not typed.** `harness/readme-numbers` reads the saved runs and writes

- the chart of each page: `docs/readme/scores.svg`, `chatbot/chart.svg`, `agent/chart.svg`, `quality/chart.svg`;
- the badges and result tables of each page, between `<!-- numbers:<name> -->` and `<!-- /numbers -->`.

`harness/readme-numbers --check` fails when a chart or a table is not what the saved runs give, and `istack check` runs it. After a new measurement, one command brings every page up to date; the sentences around the tables are read again by hand.

| Page | Its chart | From |
|---|---|---|
| Main | Four scores, one for each saved run | all of the below |
| Chatbot | Right answers by model and language | `chatbot/evals/results/<split>-scores.jsonl` |
| Order agent | Every case as a square: solved or not, by kind and language | `agent/evals/results/`, judged by the agent's own code |
| Quality and cost | Right answers against list price, each model a point with its 95% range | `quality/evals/results/models.json` |

The held-back questions are shown once their file exists; until then the practice ones are, and every table and chart says "practice questions" and the day of the run.

The main page's moving picture, `docs/readme/demo.gif`, was recorded from the public page on 22 Dec 2026 with Playwright and the Chrome on the Mac: the mountain turning, the Alpine stop, one saved answer, "Why this answer". It shows only what a visitor gets today.

## The repo's front
The owner asked on 22 Dec 2026 for the whole repo to look professional: pictures, badges, docs, dropdowns, the best practices of a public repo. Nothing here is a template: each piece is short, true, and in the brand's look.

- **Dropdowns.** Long details are folded with `<details>`, so a page reads in a minute: the search table, what each step does, what the agent does when things go wrong, the red team's table, the commands for developers, the folders. Results, the diagram, the three commands and the trade-offs stay open.
- **Pictures.** The main page shows each part's own page beside the others, and links below its badges jump to each section.
- **Docs.** The main page has a table that says which page answers which question.
- **`LICENSE`:** MIT, in the name of the GitHub account. A badge names it on every page, read from the file. Files that are not ours keep their terms, and the main page says which.
- **`CONTRIBUTING.md` and `SECURITY.md`:** what a visitor may send, how the checks run, what counts as a way round a safety rule, and how to report one in private.
- **On GitHub:** a description, the demo's link and topics, set on 22 Dec 2026. The preview picture for shared links, `docs/readme/social.jpg`, is drawn from the brand's night picture and logo; GitHub takes it only once the repo is public.

## Rules it must follow
- **No made-up numbers** (rule 8). A number in a table, badge or chart comes from a saved run, with its date and model. A number that is only in [the log](../decisions.md) is named as such, in the sentence that has it.
- **Say exactly how far a thing got,** in product.md's words, and say what is there, not what is missing. The live chat is "on" at `?ask` since 22 Dec 2026, and the pages call it that; they never call a thing "tested live" before it is. What is not there yet, such as the order agent on the public page, is a line in "What's next", with no date promised.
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
- **The reference labels.** The judges' table says "40 reference labels". No README says who made them or who didn't, and none says "human" or "by hand" (the owner, 22 Dec 2026). The method is in [the judges' spec](quality-judges.md) for whoever looks.
- **Is leaving out "provisional" hiding something?** No. The word is gone; the fact is in every table's own line ("the practice questions", the date) and once in "What's next", which says these are the questions every choice was tuned on and what the held-back ones are. A reader who checks finds the same thing the page says.
- **Do limits belong under "What's next"?** They share the section and not the list: plans first, then "Its edges today". A limit nobody plans to lift is not dressed up as a plan.
- **Badges from shields.io, or drawn here?** shields.io, static: the text is in the address, nothing is fetched from this repo, so it works while the repo is private. The line is generated, so a score in a badge can't differ from its table.
- **Which licence, and in whose name?** MIT: the usual one for a portfolio, and anyone may read, run and reuse the code. The copyright line has the GitHub account's name, which is public already; a full name is the owner's to add. The owner asked for a professional repo with its best practices on 22 Dec 2026, and a repo without a licence may not be reused at all.
- **Issue templates, a code of conduct, a changelog?** No. One person's portfolio gets few issues, and a file nobody fills in is filler.
- **What stays unfolded?** What a hiring manager checks first: results, the diagram, the three commands, the trade-offs, the limits. A dropdown hides what is looked up, not what is judged.
- **A badge for tests or a build?** No: the checks run on the owner's Mac ([ADR 0004](../adr/0004-checks-run-on-the-owners-mac.md)), so no service could back such a badge.
- **One chart for the main page, or three?** One: four scores side by side. A reader of the main page wants the size of the result, and each part's page has the chart behind its score.
- **Why not the search comparison as the chatbot's chart?** It is the better story, and it is not a saved run. The measurement run saves it; then the chart can change.
- **A GIF, or a still picture?** A GIF of 3 MB: the mountain turns, and a still picture hides that. Recorded from the public page, so it can't show more than is live.
- **Pages in Georgian too?** No. The reader is a hiring manager; the product is bilingual, and the pages show that with Georgian examples.
- **Which hard blocks does this need?** None. The tool reads files in the repo and calls no model.

## Done when
On github.com, in a real browser, each of the four pages shows its picture, badges, chart and Mermaid diagram on the light and the dark theme, every link opens, and `harness/readme-numbers --check` passes in `istack check`.
