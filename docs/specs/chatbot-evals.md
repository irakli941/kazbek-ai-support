# Chatbot: the test set
Status: tested live (22 Dec 2026, with the hosted models: seven on the practice questions, three on the held-back ones, and the gate in every merge. The demo's model was chosen with them on 22 Dec 2026; left: the other steps of the measurement run)

## What people get
Numbers that say how good the chatbot is, and a check that stops a change that makes search worse.

## How it works
`chatbot/evals/questions.jsonl` has 99 questions, each in English, in Georgian and in Georgian typed in Latin letters: 84 that the shop's pages answer, with the sections that do, and 15 they don't. 34 are for tuning (dev) and 65 for reporting (test).

| Number | Meaning | Needs a model to judge? |
|---|---|---|
| Hit rate at 1 and 5 | A right section comes first, or is among the first 5 | no |
| MRR | How high the first right section is, over the first 10 | no |
| Fact match | The answer has the expected number or word | no |
| Right refusals, wrong refusals | "I don't know" where it should, and where it shouldn't | no |
| Citation precision | Cited sections that are right ones | no |
| Groundedness | Claims in the answer that the cited text supports | yes, a judge not yet checked. Part 3 checks it against 40 labels |

Every run is saved with its date, models and settings in `chatbot/evals/results/`. The README's table is made from those files.

**The gate.** `istack check` runs the dev questions through the live chat's search on every change. The vectors of the pages and the questions are saved in the repo, so it calls no model, needs no key and takes a second. A new question, or a change in how Latin letters are read, needs its vectors made once: `gate --vectors`. It fails when hit rate or MRR falls more than 0.03 below the numbers in `chatbot/evals/baseline.json`, less than one question of the 24 in each group, so a single lost one is seen. The baseline changes only on purpose, in its own change with a line in [decisions.md](../decisions.md). The full set, with the models and the judge, runs before each README update.

**Which models.** Gemini, and at least two free ones that allow visitors from the EEA, the UK and Switzerland ([cloudflare-workers-ai.md](../platforms/cloudflare-workers-ai.md)). The best of those runs the public demo.

**How the winner is picked,** written down before the numbers were in:
1. Mistakes on the dev questions, added up over the three groups: a missing fact, a refusal where the page has the answer, an answer where it doesn't, a claim the sources don't back. Fewest wins.
2. Within three mistakes of each other counts as a tie. Then the faster one wins, then the one that uses less of the free allowance.
3. Claims the sources don't back need the judge, which runs in the overnight run at the end. Until then the winner is provisional.
4. The winner and the runner-up are run once on the test questions, and those are the numbers we report.

## Settled while grilling
- **Written by the same author as the pages: isn't it easy?** Questions avoid the page's words, and half the unanswerable ones are about things a shop could well know. It is still a made-up set, and the README says so.
- **Who judges groundedness?** The stronger model available, and never presented without the scores that need no judge.
- **How sure are the numbers?** 58 test questions a language. The README gives 95% intervals.

- **Does a gate on the tuning questions hide a loss on the others?** It could. That is why the full set runs before every README update, and the gate only has to catch breakage.

## Done when
One command prints the table, a worse search makes the check fail, and the README has the numbers.
