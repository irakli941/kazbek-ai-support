# Docs index

Start here. Find the row for your task, open only those pages, and follow their links. `istack docs` fails when a page points at something missing, is linked from no index, or contradicts another page about status.

## Every task
| Page | What it answers |
|---|---|
| [hot.md](hot.md) | Where work stands right now. `CLAUDE.md` loads it by itself. |
| [architecture/README.md](architecture/README.md) | How the system works today: parts, data, jobs, outside services. Its glossary has our words for things: use them. |
| [adr/README.md](adr/README.md) | Why it is built this way: one row per lasting choice. |

## By task
| Page | Read it when |
|---|---|
| [product.md](product.md) | You ask whether something is in scope, or how far it got. |
| [roadmap.md](roadmap.md) | You ask what phase we are in and what comes next. |
| [specs/](specs/README.md) | You build or change a feature. One file per feature. |
| [platforms/](platforms/README.md) | You touch an outside platform: its rules, limits and review requirements. |
| [architecture/security.md](architecture/security.md) | You touch sign-in, secrets, personal data, payments or a public route: the threat model and a checklist to prove. |
| [runbooks/](runbooks/README.md) | You deploy, roll back, restore or rotate a secret, or something is down. |
| [research/](research/README.md) | You are about to research something: check it isn't answered already. |

## The log
[decisions.md](decisions.md) has every decision in the order it was made. Search it:

```bash
grep -n '^## ' docs/decisions.md | tail -30    # the latest entries
grep -rn -i 'billing' docs/decisions.md docs/decisions/    # everything on one subject
```

When it grows long, its oldest entries move word for word to [decisions/](decisions/README.md) and one line each stays behind. A later entry wins over an earlier one, and an ADR or the architecture page wins over both.

## Keeping it true
- **Change the page, don't add one beside it.** Each fact has one home; other pages link to it. A new page gets a row here in the same merge.
- **Two pages disagree, or a page disagrees with the code?** Check the code on `main`, fix the wrong page on your branch, and say so on the merge's page.
- **A log entry** is `## Title (10 Jan 2027)` at the bottom of `decisions.md`: the decision, then why.
- **The full check** against `main` is the `docs-checkup` skill.
