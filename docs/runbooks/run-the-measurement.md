# Run the measurement

The run that makes every README's numbers ([the spec](../specs/overnight-run.md), [ADR 0017](../adr/0017-an-eval-step-asks-one-model.md)). It takes three days of Gemini's allowance, so start it three days before the numbers are needed.

## Before the first start
1. Nothing else heavy runs on the Mac: no demo, no other thread's tests.
2. The Mac is plugged in, and its lid stays open. The run refuses to start on battery.
3. Start from the main checkout, on an up-to-date `main`: the keys are in its `chatbot/.env`, which the tool hands to `uv` unread.
4. The order agent's instructions say "Kazbek" ([why](../specs/overnight-run.md#edge-cases)).
5. `harness/overnight --list` shows the plan and what each allowance still needs.

## Start, stop, start again
```bash
harness/overnight --fresh          # the first start of a new measurement
harness/overnight                  # every later start: only what is left
harness/overnight --until 13:00    # keep waiting for allowances until then (default 09:00)
harness/overnight --only "goes public"   # just the steps with this in their name
```
Ctrl-C stops it. Whatever was saved stays, and the next start carries on. Each step's output is in `.cache/overnight/logs/`.

With Cloudflare's paid plan the day's budget can be raised: `--cloudflare-neurons 15000` for the comparison's first stage. Without it, never above 5,000 ([why](../decisions.md)).

## Compare models fairly on speed
A host has busy quarters of an hour. Models that are asked one after another can't be compared on time, so these two runs ask them in turns, with a pause of a few seconds between calls. Both start by hand and carry on where they stopped.

```bash
cd chatbot && ../harness/heavy uv run python -m chatbot.evals.measure_answers test --in-turns 2 --hosted <model> <model> <model>
```
```bash
cd chatbot && ../harness/heavy uv run python -m chatbot.evals.measure_answers dev --in-turns 1.5 --times 20 --hosted <every model>
```
The first is stage two. The second asks 20 questions a language group only for the speed, and saves them in `results/times/`, which no score reads.

## When it ends
- **"Everything is measured."** Run `harness/readme-numbers`: it redraws every README's tables, charts and diagrams from the saved runs ([spec](../specs/readmes.md)). Then read the sentences around them again, put the comparison's table in its marked place in the main README, and point the agent's part of the tool at the held-back cases.
- **Exit 75, steps left.** An allowance is used up. Start it again after that day begins: noon in Tbilisi for Gemini, 04:00 for Cloudflare.
- **FAILED.** The last lines are printed and the rest is in the step's log. Fix it and start again; the other steps were not held up.

## What went wrong before
Nothing yet: the full run has not happened. Add to this page when it has.
