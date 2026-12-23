# 0004. Checks run on the owner's Mac, two at a time

## Status
Accepted, with the starter kit, now istack.

## Context
Free GitHub Actions minutes for private repos run out, and nothing here may be billed. Several sessions build on one laptop at once. GitHub's free plan also has no branch protection for a private repo.

## Decision
- `istack check` runs everything a merge needs, and `istack merge` writes its summary into the PR as the proof ([0019](0019-one-way-to-merge.md)). What it runs is a list of plain commands in `harness/checks`, so any language fits.
- The harness is one program, [`istack`](https://github.com/irakli941/istack-cli), installed once per machine as a single file. It depends on nothing the project chooses. `istack doctor` proves the general guards on every check run, and `harness/selftest` proves this project's own.
- `harness/checks` names the rules level the project is checked by (`istack: 3`). A newer istack checks an older project the same way; stricter rules come only as a new level, which we move to in a change of its own.
- At most two runs at a time on the Mac. A place is a local port the run holds, which the system frees when the run ends. Every project that uses the same two ports shares the limit.
- `.githooks/pre-push` refuses a push to `main`. Every Claude session (a hook in `.claude/settings.json`) and every `istack check` run switches it on, worktrees included.

## Changes
- 23 Dec 2026: rules level 3 ([0019](0019-one-way-to-merge.md)), and the formatter moved from the edit hook to the commit hook.
- 21 Dec 2026: the harness moved out of the project. The Perl and `sh` scripts for the checks, the docs lint and the formatter became the `istack` program. What istack doesn't know stayed in `harness/`: `heavy` (ADR 0010), `screens` (ADR 0007) and `selftest`.
- 21 Dec 2026: until there is a GitHub repo, `istack check` without `--pr` is the gate, and the summary goes in the merge commit ([0007](0007-merge-locally-until-the-owner-says-push.md)).
- 21 Dec 2026: the GitHub repo exists, so `istack check --pr <n>` is the gate again ([0015](0015-pull-requests-on-a-private-repo.md)).
- 23 Dec 2026: for a few hours a script of our own ran `istack check` and merged on the Mac ([0020](0020-one-repo-on-github.md)); `istack merge` is back ([0021](0021-the-private-repo-is-the-workshop-again.md)).
- 22 Dec 2026: rules level 2. The proof is written by `istack merge` instead of pasted.

## Consequences
- GitHub itself doesn't stop a merge with failing checks. For Claude the deny list does; someone who merges on GitHub's page can still skip them.
- The git hooks stop slips, not intent.
- A new machine needs istack installed once. Until then `istack check` is a command that isn't found, and Claude Code reports an error each time a skill runs, naming the missing command. The commit hook says that nothing was formatted.
- With paid or new free minutes, a workflow only has to install istack and call `istack check`.
