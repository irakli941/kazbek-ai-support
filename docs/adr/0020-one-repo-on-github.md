# 0020. One repo on GitHub, and merging on the Mac

## Status
Accepted, 23 Dec 2026. Replaces [0015](0015-pull-requests-on-a-private-repo.md), and changes [0018](0018-the-public-repo-is-a-copy-without-history.md) and [0019](0019-one-way-to-merge.md).

## Context
There were two repos on GitHub: a private one where the work was merged, and the public copy. The owner uses only the public one and asked for the private one to be deleted. `istack merge` merges GitHub pull requests, so it can't work without that repo.

## Decision
- **The workshop is the git repo on the owner's Mac.** GitHub has one repo, the public `irakli941/kazbek-ai-support`, still a copy without history made by `harness/publish`.
- **`harness/merge <page.md>` is the one way to `main`.** It brings `main` into the branch, holds the page to its rules, runs `istack check` on the result and merges exactly that commit. The page and the checks' summary become the message of the merge, so `git log --first-parent main` reads like the list of pull requests did.
- **The page says what a pull request said:** `# Title` and a `Kind:` line (feature, fix or other), then `## Why`, `## What changed`, `## Proof` and `## Review`, where each finding of `/code-review` starts with `fixed:`, `later:` or `dismissed:`, or the section says `No findings`. When they apply, on lines of their own: `Guards changed: <why>`, `Screens looked at: <which, and what you saw>` or `No screenshots: <why>`, and `No failing test: <why>`. A feature has `Tried: <what you did, and what you saw>` or `Not tried: <why>`, and a test or `No test: <why>`.
- **`origin` is this repo itself** (`git remote set-url origin .`). `istack prove` fetches `main` from `origin`, and so goes on working. `harness/publish` reads `main` directly. Nothing can be pushed to the public repo by a slip, because no remote points there.

## Not done, and why
- **Pull requests on the public repo.** Every branch and working note would be public, and a public history can't be taken back (ADR 0018).
- **A stand-in for GitHub's `gh` program,** so `istack merge` could stay. It would have to follow every change of both.
- **Merging without a script,** as before there was a repo ([0007](0007-merge-locally-until-the-owner-says-push.md)). Nothing would hold the order: checks first, then the merge of just that commit.

## Changes
- 23 Dec 2026: the `Kind:`, `Tried:` and `No test:` lines, with istack's rules level 3.

## Consequences
- Only the Mac holds the history and the workshop-only pages. The public repo holds the rest of the project, as of the last publish.
- `harness/merge` knows fewer rules than `istack merge`: it doesn't count tests or notice one that is switched off inside a file.
- Nothing refuses a plain `git merge` or `git commit` on `main`. Before, GitHub's copy of `main` could not be changed that way; now the rule in `CLAUDE.md` is all there is.
- `istack check --pr` and `istack merge` have nothing to work on here. `istack update` still works: it takes its files from istack's own repo.
