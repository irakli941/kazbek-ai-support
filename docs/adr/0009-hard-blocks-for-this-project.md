# 0009. Hard blocks for this project

## Status
Accepted, 21 Dec 2026.

## Context
ADR 0003 asks every project which hard blocks it needs, beside the general ones. We asked about each kind of harm:

| Question | Answer |
|---|---|
| Real customer data? | None. The shop, its orders and its customers are made up. |
| A production database? | None. |
| Messages to real people? | Not from the product. But the Claude that builds it is also connected to accounts of the owner's that reach real customers, and part 2 is about orders and refunds, so a mix-up is possible. |
| Money? | The product uses free tiers only. One of those connected accounts spends money. |
| Publishing? | The repo is private and gets branches only ([ADR 0015](0015-pull-requests-on-a-private-repo.md)). The demo site is public on purpose ([ADR 0016](0016-the-demo-site-is-a-cloudflare-worker.md)). |
| Secrets? | The model keys in `chatbot/.env`, and the token that can publish, in `site/.env`. |

## Decision
`permissions.deny` in `.claude/settings.json` also blocks:
- A push that overwrites (`+`, `--mirror`), deletes a branch, or names an address instead of `origin`. The general rules know only `--force`, `-f` and `main`.
- `git remote add` and `gh repo create`, so the work goes to one private repo and nowhere else.
- Reading or changing any `.env` (a `Read` rule covers edits too) on the disk, since a worktree sits outside this folder. The program reads it; Claude doesn't need to. Names go in `.env.example`.
- Four connected accounts of the owner's that have nothing to do with this project: `mcp__ddd4704f…`, `mcp__617e6d1b…`, `mcp__613f5627…` and `mcp__99811c56…`. Between them they reach real customers and spend money.

`harness/selftest` fails when one of them goes missing.

## Not done, and why
- **A block on paid model calls.** A deny rule can't see what a program calls. The key is on Google's free tier, and the demo has a daily cap.
- **A block on email.** Sending one already needs the owner's yes, and nothing here is about email.

## Consequences
- A deny rule reads the command Claude writes. It stops slips, not a program that opens the file itself.
- A block goes only when the owner takes it out.

## Changes
- 23 Dec 2026: the owner lets Claude run `harness/publish`, which pushes a checked copy of `main` to the public repo ([ADR 0018](0018-the-public-repo-is-a-copy-without-history.md)). No line of the deny list changed, and the script won't make a repo for Claude.
- 23 Dec 2026: `origin` was this repo itself for a few hours, and is the private GitHub repo again ([0021](0021-the-private-repo-is-the-workshop-again.md)). Every block stayed, and no remote points at the public one.
- 22 Dec 2026: `git commit -n` and `-an` are blocked too, and so are the other `gh` commands that merge. It is the short form of `--no-verify` and would skip the new pre-commit hook ([0019](0019-one-way-to-merge.md)).
- 21 Dec 2026: the owner took out the block on every `git push`, so branches reach GitHub. Pushes to `main` and force pushes stay blocked by the general rules. We expected `git remote add` and `gh repo create` to go too; the owner made the repo, so they stay.
- Ids belong to this owner's connections. Someone else who copies the repo writes their own.
- 22 Dec 2026: a checked copy of `main` also goes to one public repo ([ADR 0018](0018-the-public-repo-is-a-copy-without-history.md)). No block was taken out for it: the owner publishes, and `harness/publish` refuses to in a Claude Code session. The four accounts are named by id only, since this page is in the copy.
