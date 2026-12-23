# ai-support-stack: what it does

The scope. Nothing outside this page gets built without the owner's yes.

## What it is
An AI customer-support stack for Kazbek, a fictional online shop for outdoor gear. It has three parts that share one fake shop: its help pages, products, orders and customers. Each part lives in its own folder, runs on its own, and can later become its own public repo.

1. **Store knowledge chatbot** answers shoppers from the shop's help pages, in English and Georgian, shows which page each answer came from, and says "I don't know" when the pages don't cover it.
2. **Order support agent** looks up orders, starts returns and applies discounts through tools. A person approves every refund.
3. **Quality and cost layer**, started once the other two are tested live, measures how good and how expensive the answers are, checks its own judges on answers made wrong on purpose, attacks the system on purpose, and saves money with caching and model routing.

Models are free: a hosted one (Gemini's free tier) for running it on your own computer and for the measurements, because small local models are weaker at Georgian, and open models on Cloudflare for the public demo. No model runs on the Mac (the owner, 22 Dec 2026; a local one was the fallback before). Every README shows the numbers of each, and says which one the public demo runs.

## Who it is for
- **Engineers and other visitors** who open the repo, read a README, and want to run it in minutes and see honest numbers.
- **In the story:** shoppers who ask in English or Georgian, and the shop's support person who approves refunds.

## Status words
Used the same way here, in PRs and in every message to the owner.

| Word | Means |
|---|---|
| planned | In scope, not yet finished on `main`. Once work starts, the status line of its spec says how far it is |
| built | All of it on `main` with passing tests, switched off or never run against the real thing |
| on | Switched on for users |
| tested live | Run end to end against the real service or device, with the date and how |

"On" and "tested live" are separate facts. A feature can be one without the other, so write both.

This stack has no public users, so "on" means it is what the chat page or dashboard does by default, and "tested live" means run in a real browser on the owner's Mac against the real model, never a fake one.

## Features
A feature past "planned" links to its spec: `[Name](specs/name.md)`. "Tested live" is "no", or the date and how. `istack docs` compares each row with its spec.

| Feature | Status | Tested live |
|---|---|---|
| [The shop: help pages in English and Georgian, and products](specs/shop.md) | on | 21 Dec 2026, chat page in a real browser |
| [Part 1: search that combines keywords and meaning, merged by rank](specs/chatbot-search.md) | on | 21 Dec 2026, chat page in a real browser |
| [Part 1: answers with citations, in the shopper's language, or "I don't know"](specs/chatbot-answers.md) | on | 21 Dec 2026, chat page in a real browser |
| [Part 1: hosted models behind one switch, each measured. The local fallback is out of the code (the owner, 22 Dec 2026)](specs/chatbot-answers.md) | on | 21 Dec 2026, with Gemma 4 26B on Cloudflare. The other host as the fallback is built, not tried live |
| [Part 1: chat page](specs/chatbot-page.md) | on | 21 Dec 2026, chat page in a real browser |
| [Part 1: test set of 50+ questions with hit rate, MRR and groundedness](specs/chatbot-evals.md) | built | 22 Dec 2026, with the hosted models: seven on the practice questions, three on the held-back ones |
| [Part 1: quality gate: a small fixed set of questions, search numbers only, stops a merge that makes them worse](specs/chatbot-evals.md) | on | 23 Dec 2026, in every merge |
| [Part 1: the demo's model chosen now: two or more free models that allow visitors from the EEA, the UK and Switzerland, measured beside Gemini](specs/chatbot-evals.md) | on | 22 Dec 2026, Inkling 2 Small answers on the published site |
| [Part 1: "Why this answer": the search, the passages and their scores, model, time, tokens and cost](specs/chatbot-why.md) | on | 21 Dec 2026, chat page in a real browser |
| [Part 1: take a cited passage out, ask again, and see both answers side by side](specs/chatbot-why.md) | on | 21 Dec 2026, chat page in a real browser |
| [Part 1: Georgian typed in Latin letters is understood](specs/chatbot-search.md) | on | 21 Dec 2026, chat page in a real browser |
| Part 1: a second search with a rewritten question before "I don't know", kept only if it wins | planned | no |
| [The shop: customers and orders](specs/shop-orders.md) | built | 21 Dec 2026, through the order agent |
| [Part 2: order, return and discount tools over MCP](specs/agent-tools.md) | built | 21 Dec 2026, in a browser with the hosted models |
| [Part 2: a person approves every refund](specs/agent-tools.md) | built | 21 Dec 2026, in a browser with the hosted models |
| [Part 2: safety: step limits, failing tools, prompt injection, hidden personal data, audit log](specs/agent-safety.md) | built | 23 Dec 2026, in a browser with the live site's models. The step limit is shown by tests only |
| [Part 2: research sub-agent](specs/agent-safety.md) | built | 23 Dec 2026, in a browser with the live site's models |
| [Part 2: agent test set in the checks](specs/agent-evals.md) | built | 22 Dec 2026, 90 held-back plays with the hosted models |
| [Part 3: judges, checked on 150 answers with one fact changed and 859 real ones](specs/quality-judges.md) | built | 21 Dec 2026, dashboard and both chat pages in a real browser |
| [Part 3: red-team suite](specs/quality-redteam.md) | built | 22 Dec 2026, all 70 attacks on the programs with the live site's models |
| [Part 3: model gateway with tracing, prompt and semantic caching, and routing](specs/quality-gateway.md) | built | 21 Dec 2026, dashboard and both chat pages in a real browser |
| [Part 3: the gateway caps requests and tokens, and falls back to a second model, measured on the same questions, when the main one fails or is over its free limit](specs/quality-gateway.md) | built | 21 Dec 2026, dashboard and both chat pages in a real browser |
| [Part 3: dashboard of quality and cost per conversation; per route: time (p50 and p95), tokens and cost per 1,000 requests at list price; and every fallback](specs/quality-dashboard.md) | built | 21 Dec 2026, dashboard and both chat pages in a real browser |
| [Publishing: one hosted demo site for all three parts, living on a real 3D Mount Kazbek](specs/demo-site.md) ([its speed](specs/demo-site-speed.md), see below) | on | 23 Dec 2026, the published site in Chrome |
| [The demo site: a question lands on the mountain as a light, and the light opens "Why this answer"](specs/demo-site-asking.md) | on | 22 Dec 2026, a typed question in each language on the public page in Chrome |
| [The demo site: scrolling down from the mountain leads into the test results, and a switch in the corner goes to either](specs/scroll-to-results.md) (owner's ask, 23 Dec 2026) | on | 23 Dec 2026, the published site in Chrome, desktop and phone size, English and Georgian |
| [The demo site: today's numbers under the page's words, and other visitors' questions as small lights with no words, on the public page](specs/demo-site-live.md) | on | 22 Dec 2026, public page in Chrome, desktop and phone |
| [The demo site: Replay, saved questions that play when nobody is asking](specs/demo-site-replay.md) | on | 22 Dec 2026, public page in Chrome |
| [The demo site: three stops on the real route to the summit, each with customers' questions, and one card, where the answer, the order agent and the refund receipt open](specs/demo-site-lights.md) (in place of [the gear sets](specs/demo-site-journey.md), dropped) | on | 22 Dec 2026, public page: the stops, typing and the refund, in English and Georgian |
| [Publishing: the live chat, the chatbot on a free host with a limit per visitor and a daily cap](specs/live-chat.md) | on | 22 Dec 2026, the published site, in English, Georgian and Latin letters |
| [Publishing: the live order agent, its own copy of the shop for each visitor for a day, with the same safety rules and limits](specs/live-agent.md) | on | 22 Dec 2026, the published agent: a refund from the question to paid, in English and Georgian |
| [The live numbers and other visitors' lights: today's answers, refunds, checks that stopped something and cost, and a light for each question with no words](specs/live-numbers.md) | on | 22 Dec 2026, the published site: answers, a refund and the real cost counted |
| [The model comparison: seven models on the practice questions, the best three on the held-back ones, for the dashboard and the README; one model stays on for the chat and one for the order agent](specs/chatbot-evals.md) | on | 22 Dec 2026, finished with the hosted models |
| [The rest of the measurement run: the search, prompt, judge and red-team steps, one command, which carries on after a limit or a stop](specs/overnight-run.md) | built | no |
| [Part 1: every answer of that comparison graded blind, beside the exact checks](runbooks/grade-the-answers.md) | on | 22 Dec 2026, all 1,299 answers |
| [A daily stop on what Cloudflare's AI costs: $0.50 for the demo, $3 for our own runs](specs/ai-spend-stop.md) (owner's ask, 22 Dec 2026) | on | 22 Dec 2026, the gateway refused the 23rd call at a test cap of $0.01 |
| [A limit on requests to the live addresses that ask no model: 240 a minute for each visitor](specs/request-limit.md) | on | 23 Dec 2026, the published site, by script: refused after 243 requests, open again a minute later |
| [No hourly limit for the owner's browser and our own live tests; every other visitor keeps theirs](specs/owner-pass.md) (owner's ask, 22 Dec 2026) | on | 22 Dec 2026, the published site, in Chrome and by script |
| [Publishing: the dashboard on the demo site, saved measurements only, in both languages: all seven models, every answer a light that opens](specs/public-dashboard.md) | on | 23 Dec 2026, public page in Chrome, computer and phone size, both languages |
| [Publishing: a README of the same standard for the repo and each part, its numbers and charts drawn from the saved runs, each with its date, and films of the live page](specs/readmes.md) (see below) | built | 22 Dec 2026, github.com in Chrome |
| [Publishing: the public repo, a copy of `main` without history, checked for private details, dead links and keys before each push](specs/public-copy.md) (owner's ask, 22 Dec 2026) | on | 22 Dec 2026, github.com signed out |

Every part also has a README with its numbers and the date they were measured, a short demo and an architecture diagram.

## At publish time
Asked for by the owner on 21 Dec 2026. Built in phase 4, when all three parts are tested live. The owner said to start on 21 Dec 2026: the mountain is online at an address nobody is told about, and the rest joins it as it is finished.

**One live demo site for all three parts** ([the spec](specs/demo-site.md))
- Its first screen is Mount Kazbek in real 3D, built from open elevation and satellite data, which turns slowly by itself. The owner chose this on 21 Dec 2026, and everything else on the site happens on the mountain.
- Over it are stars and the moon in the phase it really has that night (the owner asked for both on 21 Dec 2026).
- The real route leads over three stops, Trail, Alpine and Summit. Each has three customers' questions ready, only in the page's language, and everything opens in one card. The mountain turns by itself and can't be dragged. There are no shop pages and no gear sets (the owner asked for this on 21 Dec 2026).
- A visitor types a question about the shop, in English or Georgian. It lands on the mountain as a light and the answer opens (part 1). Pressing a light opens "Why this answer".
- Made-up orders are handled too. A refund arrives as a paper receipt, and the visitor, playing the person who approves it, signs it with a swipe (part 2).
- Live numbers stand around the mountain: questions answered, refunds approved, things the checks stopped, cost (part 3). "Attacks blocked" would be a guess: on the live page an attack and a mistake look the same ([live-numbers](specs/live-numbers.md)). They are numbers only, never what another visitor typed; other visitors show as lights.
- When nobody is asking, saved test questions play, each marked "Replay".
- Each visitor sees and changes only their own copy of the orders. All made-up data resets once a day.
- A free host that asks for no card. A limit per visitor and a daily cap protect the free model quota, with a friendly "demo limit reached" message.

**A README for each repo that looks top-tier and is built on proof,** at the level of [claude-obsidian](https://github.com/AgriciDaniel/claude-obsidian), in the same look as the demo. In this order:
1. A header with one line and one paragraph that say what it is. No badges ([why](decisions.md#the-readmes-second-version-filmed-drawn-and-rewritten-22-dec-2026)).
2. A link to the live demo, then a film of it in use, then the main figures as one drawn strip.
3. What each part does, with its own film.
4. The architecture, as a diagram drawn in the brand's look.
5. What was found: what we tried, what won, and why.
6. The results, in a table with dates.
7. A quick start of three commands.
8. "What's next": the plans and the limits, in one short section and nowhere else.

It reads like a project worth trying, not like a disclaimer (the owner, 22 Dec 2026): the exciting things first, every number with its date, no hedging words spread through the text, and nothing about who labelled what. Every claim stays true.

The owner widened this on 22 Dec 2026 to the whole repo's front: long details in dropdowns, pictures of each part, a table of the docs, a licence, short contributing and security notes, and a description, topics and preview picture on GitHub ([the spec](specs/readmes.md#the-repos-front)).

## Look
One identity for every page, which the owner said yes to on 21 Dec 2026: Kazbek in snow and rock, in black and white, with contour lines from its real heights and one orange for what is drawn on it. No green anywhere. [store/brand/README.md](../store/brand/README.md) is its home: the two surfaces (night and paper), the colours, the type, the controls, the map, the light that stands for a conversation, the icons, motion, charts and voice. Pages take their colours and controls from `store/brand/brand.css`.

- The demo site and the dashboard live on night. The demo site is not held back for phones or slow computers.
- The refund receipt and the chat pages a reader runs on their own computer are paper.
- The logo is the mark and KAZBEK in capitals, in one colour, white on night and black on paper. The shop is "Kazbek" in Latin letters in Georgian text too (the owner, 21 Dec 2026). [store/README.md](../store/README.md#the-logo) says which file is for what.

## On hold
Nothing right now.

## Not doing
- A public website. Everything runs on the reader's own machine. The one exception is the demo site, described above.
- Real payments, real customers, or a connection to a real shop.
- Sign-in, accounts, or a design beyond one small chat page, one dashboard and the demo site.
- A game on the demo site.
- Languages other than English and Georgian.
- Training or fine-tuning a model.
