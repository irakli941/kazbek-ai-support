# 0019. `istack merge` is the one way to `main`

## Status
Accepted, 22 Dec 2026, with istack's rules level 2. Changes [0004](0004-checks-run-on-the-owners-mac.md) and [0015](0015-pull-requests-on-a-private-repo.md).

## Context
A rule said to run the checks before a merge and paste the result into the PR. Nothing held it. A commit could be added after the checks, or nobody ran them. A branch could also pass on an old `main` and break the new one.

Teams that publish how their agents work put these steps in code and not in instructions. The list is in [istack-cli's research page](https://github.com/irakli941/istack-cli/blob/main/docs/research.md).

## Decision
- **`istack merge <n>` merges, and nothing else does.** The deny list refuses `gh pr merge` and the same call through the API.
- It merges the newest `main` into the branch, runs every check on the result and merges that commit only. Merges of one repository wait for each other.
- **The PR's own rules come first,** because they take seconds: the review is answered, a bug fix is proven, a loosened check has a reason, a changed screen is shown.
- It writes what passed into the PR, so the proof is never typed by hand.
- **A review ends.** At most two rounds, and a finding can be fixed, written down for later or dismissed with a reason. Without an end, each round finds something smaller and the change grows.

- **The commit hook is istack's, with this project's own lines marked "Ours" or "This project's own".** A newer one from istack replaces the rest and keeps those.
- **The site's packages are installed first,** because the newest `main` may bring new ones. `uv run` does that by itself for Python.

## Not done, and why
- **Checks each time Claude stops.** They slow every step, and a half-done change fails them for no reason.
- **A second agent that must approve.** It costs tokens on every PR. `/code-review` is there, and the rule makes sure it was run.
- **GitHub's merge queue.** It isn't there for private repositories on the free plan.

## Changes
- 23 Dec 2026: rules level 3. A page says what it is in a `Kind:` line, and the rules for a fix and a feature follow from that and not only from the title. A feature has a test and was tried in the running app, or says why not.
- 23 Dec 2026: there are no pull requests any more, so `harness/merge` took the place of `istack merge` ([ADR 0020](0020-one-repo-on-github.md)). The order stays: the rules, the checks, then the merge of exactly what passed.

## Consequences
- A merge takes as long as the checks, unless they already passed on exactly the same files.
- The review is as honest as whoever writes it. istack sees that each finding has an answer, not that the answer is right.
