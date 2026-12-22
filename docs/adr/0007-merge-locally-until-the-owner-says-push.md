# 0007. Merge locally until the owner says push

## Status
Replaced by [0015](0015-pull-requests-on-a-private-repo.md) on 21 Dec 2026.

## Context
The kit expects a GitHub pull request for every change. The owner wants no GitHub repo, no remote and no push until the end.

## Decision
- Work happens on a branch and lands on `main` with `git merge --no-ff`. The merge commit carries what a PR body would: why, what changed, proof, and the summary of the checks.
- `istack check` without `--pr` is the gate. Its `screens` line in `harness/checks` runs `harness/screens`, which stands in for what `--pr` does: it compares with the local `main` and looks for the screenshots line in the branch's commit messages.
- `starter` stays the only remote, and it refuses pushes. It points at the first starter kit, which [istack](https://github.com/irakli941/istack) replaced.
- A newer istack program needs no change here (ADR 0004). A newer istack template shares no history with this repo, so it is compared and worked in by hand on a branch. The `start-project` skill stays deleted.

## Changes
- 21 Dec 2026: `istack check` replaced `harness/check --branch`, and template updates are compared by hand instead of merged from `starter`.

## Consequences
There is no copy of the work outside this Mac until the owner says push. When a repo exists, `istack check --pr` takes over, `harness/screens` and its line go, and this record is replaced.
