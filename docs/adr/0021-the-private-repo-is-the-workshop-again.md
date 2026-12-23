# 0021. The private repo is the workshop again

## Status
Accepted, 23 Dec 2026. Replaces [0020](0020-one-repo-on-github.md), and brings back [0015](0015-pull-requests-on-a-private-repo.md) and [0019](0019-one-way-to-merge.md).

## Context
For a few hours on 23 Dec 2026 the work was merged on the owner's Mac only, because the private GitHub repo was going to be deleted. That left no second copy of the history. When the owner saw that price, the choice was to keep the private repo and use it every day.

## Decision
- **`origin` is the private GitHub repo, `irakli941/ai-support-stack`.** A branch is pushed, gets a pull request, and is merged with `istack merge <n>`. The Mac's `main` only follows it, with `git pull --ff-only`.
- **Nothing stays only on the Mac.** A branch that isn't merged is pushed too.
- **No forced push.** If the two histories don't fit, stop and tell the owner.
- **The public repo is made from the private one.** `harness/publish` fetches `origin`, copies its `main` without the private pages and lines, and runs its rules before every push ([0018](0018-the-public-repo-is-a-copy-without-history.md)). Claude runs it.
- **The private repo is not deleted.** It is the backup.

## Not done, and why
- **Merging on the Mac, with a push to GitHub as a backup.** Someone has to remember the push, and the merge script knew fewer rules than `istack merge`.
- **A `git revert` of the move.** Later work built on it: istack's rules level 3, and Claude's publishing.

## Consequences
- What git ignores is still only on the Mac: the `.env` files with the keys, on purpose, and caches.
- A merge needs GitHub to be up.
- `main` is private on GitHub's free plan, so no branch protection there: the pre-push hook and the deny list hold it.
