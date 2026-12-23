# 0010. One heavy job at a time on the owner's Mac

## Status
Accepted, 21 Dec 2026. Changed on 22 Dec 2026: no chat model runs on the Mac any more (the owner), so `harness/heavy --model` is gone. The same day the search models went too, so an eval run is no longer heavy.

## Context
The Mac has 16 GB of memory, and the owner works on it while two or more threads build. A 12B chat model, the search models and two builds at once pushed 11 GB into swap: the Mac crawled, and one answer took 58 seconds, so the measurement was worthless too.

## Decision
- **Heavy** means: a browser test suite, and the measurement run, which nothing else should slow. An eval run asks hosted models and takes under 100 MB, measured on 22 Dec 2026.
- **`harness/heavy <command>` runs it.** One at a time across all threads and worktrees, by holding a local port, as `istack check` does. It waits until 3 GB are free, and gives up with a reason after 30 minutes.
- **No AI model on the Mac.** Every one is hosted. The hook still refuses `mlx_lm.server`, so one isn't started by habit.
- **A hook enforces it.** Claude Code runs `harness/heavy --hook` before each command and refuses a heavy one that doesn't go through it. `harness/selftest` proves both.

## Not done, and why
- **A shared model server that stays up.** It would save the half minute of loading and hold 7 GB all day.
- **Killing jobs when memory runs low.** A half-finished measurement is lost. Not starting is cheaper.

## Consequences
- Threads wait for each other. A long eval run holds up the next one, so runs save as they go and can be cut into short ones.
- The hook knows the commands we use today. A new kind of heavy job is added to its pattern, with a case in `harness/selftest`.
