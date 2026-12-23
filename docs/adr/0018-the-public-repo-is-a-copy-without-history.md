# 0018. The public repo is a copy without history

## Status
Accepted, 22 Dec 2026. Changes [0015](0015-pull-requests-on-a-private-repo.md) and [0009](0009-hard-blocks-for-this-project.md).

## Context
On 22 Dec 2026 the owner asked for the repo to be public. Its history was searched first: no key in 302 commits or 27 pull requests, but working notes and account names that are nobody else's business, and a public history can't be taken back. The owner chose a public repo with no history.

## Decision
- **Two repos.** `irakli941/ai-support-stack` stays private and is the workshop: branches, pull requests and checks as before (ADR 0015). `irakli941/kazbek-ai-support` is public and holds a copy of `main`.
- **`harness/publish` makes the copy:** the committed files of `main`, without the pages in its `LEFT_OUT` list and without Markdown lines that end with `<!-- private -->`. Each publish is one commit by the owner's GitHub noreply address.
- **Rules guard the copy** against private details, dead links and keys. They run on the exact files before a push, and on every merge as `check public-copy`.
- **Claude publishes, with `harness/publish` and nothing else** (since 23 Dec 2026, see Changes). The hard blocks of ADR 0009 stay as they are, and in a Claude Code session the script refuses to make a repo.
- **Nothing is changed in the public repo by hand.** A visitor's correction is made in the workshop and arrives with the next publish.

## Not done, and why
- **Making the workshop public.** Its history is permanent once seen.
- **Rewriting the workshop's history.** It needs a forced push, breaks the other threads' branches, and GitHub keeps the old commits reachable for a while.
- **Giving the public repo the workshop's name.** Branches pushed by a session that hadn't heard would land in public.
- **A commit for each merge.** A merge's title is written for the workshop.
- **A repo for each part** (the plan in ADR 0015). One repo shows the whole stack and is one thing to keep true. The parts still share only the shop (ADR 0008), so one can leave later.

## Changes
- 23 Dec 2026: the owner asked Claude to publish. Before, only the owner did, and the script refused in a Claude Code session, so the public repo stayed behind `main` while every step waited for a command in a terminal. The rules for keys and private details run on every publish as before.
- 23 Dec 2026: the copy is made from the private repo's `main` on GitHub, as at first. For a few hours it was made from the Mac's ([0020](0020-one-repo-on-github.md), [0021](0021-the-private-repo-is-the-workshop-again.md)).

## Consequences
- A page that links a pull request or a commit fails the check: neither opens for a visitor.
- A new page that is only for the workshop goes in `LEFT_OUT`, and its row in an index gets the private mark.
- The public repo is behind `main` until the next publish ([runbook](../runbooks/publish-the-public-copy.md)).
- The public history says when, never why. The why is in [decisions.md](../decisions.md), which is in the copy.
