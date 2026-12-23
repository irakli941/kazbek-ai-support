# Roadmap

What comes in which order. The state of each feature is in [product.md](product.md).

Phases 1 and 2 run side by side, each on its own branch and in its own folder. Phase 3 starts when both are tested live. Each phase ends in something that can be checked. The models are hosted, on the owner's free keys; none runs on the Mac. The labels part 3 checks its judges against are made at the end of part 1.

## Phase 0: setup
Scope, stack, strict checks. Done when `istack check` passes with nothing skipped.

## Phase 1: store knowledge chatbot
1. The shop's help pages and products, English and Georgian.
2. The test set, written before the search is tuned.
3. Search: keywords, meaning, both, then reranking. Each step is compared with at least one other option on the test set, in both languages, and the table goes in [decisions.md](decisions.md).
4. Answers with citations and "I don't know". Georgian in Latin letters. The free models compared, and the demo's one chosen. The quality gate. The chat page.
5. Tested live in a browser in both languages. README with demo and diagram; it shows the practice numbers, named as such and dated, and its final ones come from the overnight run.
6. 40 real part 1 answers labeled twice for part 3, the second time without seeing the first labels.

## Phase 2: order support agent
Customers and orders, MCP tools, refund approval, safety, the research sub-agent, the agent test set. Tested live.

## Phase 3: quality and cost layer
Judges checked against the 40 labels, red team, gateway, caching, routing, dashboard. Tested live.

## The overnight measurement run
When all three parts are built, and before the READMEs' final numbers: every comparison and the held-back test questions, for all parts ([why](decisions.md)). It confirms or changes the provisional choices. One command runs it, `harness/overnight` ([spec](specs/overnight-run.md), [runbook](runbooks/run-the-measurement.md)): built and tried with canned answers on 22 Dec 2026, not yet run in full. The Mac has to stay plugged in, with its lid open.

The free allowances decide how it is cut up, so runs save as they go and carry on where they stopped:
- Gemini 3.5 Flash-Lite allows 500 requests a day for all parts together, starting again at noon here ([platforms/gemini.md](platforms/gemini.md)). The plan needs about 1,490: three of its days. Left on from an evening, the run ends shortly after noon two days later.
- Cloudflare's 10,000 neurons start again at 04:00 here. The plan needs about 12,300, and at most 17,000 more for stage two of the comparison; it uses at most 5,000 a day unless told otherwise. On the paid plan it is two days and about $0.35 at most.
- Done on 22 Dec 2026: seven models on the practice questions, the best three on the held-back ones, and those three as the order agent. The chat runs Inkling 2 Small and the agent DeepSeek V4.1 Flash ([decisions.md](decisions.md)).
- Part 3 needs the held-back questions too: the judges on Gemini. The judge in use was checked on 1,009 answers on 22 Dec 2026; next it gets to see the question, measured on a fresh set ([spec](specs/quality-judges.md)). The red team ran again on the live models on 22 Dec 2026. So did the reuse of kept replies, saved as a run this time.
- The order agent's instructions say "Kazbek" and its prices are in dollars since 22 Dec 2026, so the new numbers are about the renamed agent.
- No model runs on the Mac (the owner, 22 Dec 2026). The chatbot's steps wait for the search the live chat's thread is moving to Cloudflare.

## Phase 4: publish
Started on 21 Dec 2026, when the owner said so: the mountain is online, and since 22 Dec the public repo too ([runbook](runbooks/deploy-the-site.md)). Left:
- The demo site for all three parts goes up on a free host that asks for no card ([product.md](product.md)). It is built ahead of that, step by step, in `site/` ([demo-site.md](specs/demo-site.md)): the mountain first, then asking, refunds, live numbers and Replay. The limits per visitor and per day are built and tested in phase 1. Google's terms allow only its paid tier for visitors from the EEA, Switzerland and the UK ([platforms/gemini.md](platforms/gemini.md)), so the demo runs another free model, chosen in phase 1 by measuring.
- Right after the repo is public, since GitHub offers neither before: switch on private vulnerability reports, which `SECURITY.md` points to (`gh api -X PUT repos/irakli941/kazbek-ai-support/private-vulnerability-reporting`), and upload `docs/readme/social.jpg` under Settings, Social preview ([spec](specs/readmes.md#the-repos-front)).
- Each part copied out with its own copy of the shop, one public repo each, with the README product.md describes. The numbers, diagram, quick start and trade-offs are written when each part is measured, so what is left here is the header, badges, demo button and moving picture.
