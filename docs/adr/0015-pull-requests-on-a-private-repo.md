# 0015. Work reaches main through pull requests on a private repo

## Status
Accepted, 21 Dec 2026. Replaces [0007](0007-merge-locally-until-the-owner-says-push.md). Set aside for a few hours on 23 Dec 2026 ([0020](0020-one-repo-on-github.md)), and back since ([0021](0021-the-private-repo-is-the-workshop-again.md)).

## Context
On 21 Dec 2026 the owner asked to move the work to GitHub. Half-built work shouldn't be public in a portfolio, and there was no copy of it outside one Mac.

## Decision
- `origin` is the GitHub repo `irakli941/ai-support-stack`, private. The owner decides when it becomes public.
- A branch is pushed, gets a pull request, and is merged with `istack merge <n>`, which runs the checks on the Mac first (ADR 0004, [ADR 0019](0019-one-way-to-merge.md)).
- `main` is never pushed to. The deny list and the pre-push hook hold that. The first upload of `main` was the one exception: the owner ran it.
- Before that upload the whole history was searched for keys: the values in `chatbot/.env` themselves, the shapes of common keys, and detect-secrets on every tracked file. Nothing was found.

## Not done, and why
- **Checks on GitHub Actions.** The checks load 5 GB of search models, and a private repo's free minutes run out (ADR 0004).
- **Branch protection.** GitHub's free plan has none for a private repo. When the repo becomes public it is free: switch it on that day.

## Changes
- 22 Dec 2026: `istack merge` took the place of `istack check --pr <n>` and `gh pr merge <n> --merge` ([ADR 0019](0019-one-way-to-merge.md)).
- 22 Dec 2026: the owner asked for a public repo and chose one without history. This repo stays private and is the workshop; the public one is a copy ([ADR 0018](0018-the-public-repo-is-a-copy-without-history.md)). One public repo for the whole stack comes before a repo for each part, and branch protection goes on the public one.

## Consequences
- `harness/screens` is gone: `istack check --pr` looks for the screenshots itself.
- Most commits carry the Mac's own address as their author, so GitHub doesn't count them as the owner's. Each part gets a repo of its own at publish time, which is when that is put right.
