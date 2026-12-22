# 0017. A measurement step asks one model, and stops at a limit

## Status
Accepted, 22 Dec 2026.

## Context
Every number in a README comes from a saved run (rule 8). The free models have daily limits, so the measuring takes several days, and the gateway answers a used-up model's question with the next one. A result that two models wrote, or half a result reported as whole, would be a made-up number. The owner's rule, 22 Dec 2026: a run never switches models; at a limit it waits and carries on; each result file names one model.

## Decision
- **One step, one model, one result file.** `harness/overnight.toml` lists the steps and `harness/overnight` runs them.
- **A runner asks its model directly,** never through the gateway's list of stand-ins. Where the running programs are measured (the red team, the reuse of kept replies) the gateway is started with `ONLY_MODEL`, and a reply by any other model counts as not asked.
- **Exit 0** means the result is whole. **Exit 75** means a limit stopped the run and what it had is saved; started again, it asks only for what is missing. Any other exit is a failure.
- **A used-up day stops a run at once.** A limit for a minute is waited out inside the runner.
- **A runner says what it asked for** in a line `USED <calls> <tokens read> <tokens written>`, so that Cloudflare's allowance, which must never be run into, can be counted.
- The three parts share no code ([ADR 0008](0008-parts-share-only-the-shop.md)). Each has these few lines of its own.

## Not done, and why
- **Sending every measurement through the gateway.** Its kept replies would be counted as a model's speed.
- **A model that takes over, marked in the file.** One table would then hold two models' answers.
- **Waiting inside the runner for the next day.** The other providers would sit unused for hours.

## Consequences
- A full measurement takes as many days as the smallest allowance needs: three for Gemini 3.5 Flash-Lite ([overnight-run.md](../specs/overnight-run.md)).
- A table from an unfinished file says "NOT FINISHED", and nothing is reported from it.
- A new runner has to keep the two exit codes and the line, or the run can't tell a limit from a bug.
