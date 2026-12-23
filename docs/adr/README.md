# Architecture decision records

One short file per lasting technical choice. Every decision, small or large, is also logged in [decisions.md](../decisions.md) in the order it was made. Why both exist: [0001](0001-record-decisions-twice.md).

## Index
| # | Decision | Status |
|---|---|---|
| [0001](0001-record-decisions-twice.md) | A log of every decision, and a record for each lasting one | Accepted |
| [0002](0002-one-workflow-pack-and-indexed-docs.md) | pstack is the one workflow pack; `docs/` is an indexed wiki with checks | Accepted |
| [0003](0003-guardrails-as-checks.md) | Strict linting always; a repeated correction becomes a lint rule or a test | Accepted |
| [0004](0004-checks-run-on-the-owners-mac.md) | Checks run on the owner's Mac, two at a time | Accepted |
| [0005](0005-unproven-features-ship-off.md) | Unproven features merge switched off | Accepted |
| [0006](0006-python-uv-and-free-models.md) | Python with uv; free models, hosted first and local as the fallback, behind one OpenAI-style client | Accepted |
| [0007](0007-merge-locally-until-the-owner-says-push.md) | Branches merge locally until the owner says push | Replaced by 0015 |
| [0008](0008-parts-share-only-the-shop.md) | The three parts share the shop's files and nothing else | Accepted |
| [0009](0009-hard-blocks-for-this-project.md) | Blocked outright: new remotes and repos, reading `.env`, and the owner's other connected accounts | Accepted |
| [0010](0010-one-heavy-job-at-a-time.md) | One heavy job at a time on the Mac, with memory to spare, through `harness/heavy` | Accepted |
| [0011](0011-search-in-memory.md) | The chatbot searches in memory, without a vector database | Accepted |
| [0012](0012-a-fooled-agent-can-do-little.md) | A fooled agent can do little: tools in their own process for one customer, rules in code, the customer confirms, a person pays | Accepted |
| [0013](0013-one-gateway-in-front-of-the-models.md) | One gateway in front of the models, and it keeps no text | Accepted |
| [0014](0014-the-demo-site-is-typescript-and-three-js.md) | The demo site is TypeScript and three.js in a fourth folder, drawing a mountain made beforehand from open data | Accepted |
| [0015](0015-pull-requests-on-a-private-repo.md) | Work reaches `main` through pull requests on a private GitHub repo | Accepted |
| [0016](0016-the-demo-site-is-a-cloudflare-worker.md) | The demo site is one Cloudflare Worker, published by hand from the Mac | Accepted |
| [0017](0017-an-eval-step-asks-one-model.md) | A measurement step asks one model, stops at a limit with what it has, and carries on when started again | Accepted |
| [0018](0018-the-public-repo-is-a-copy-without-history.md) | The public repo is a copy of `main` without history, made and published by `harness/publish` | Accepted |
| [0019](0019-one-way-to-merge.md) | `istack merge` is the one way to `main` | Accepted |
| [0020](0020-one-repo-on-github.md) | One repo on GitHub, the public copy; branches merge on the Mac | Replaced by 0021 |
| [0021](0021-the-private-repo-is-the-workshop-again.md) | The private GitHub repo is the workshop again, so nothing is only on the Mac | Accepted |
| [0022](0022-the-results-run-inside-the-mountains-page.md) | The test results run inside the mountain's page, in a shadow tree filled from their published files | Accepted |

0001 to 0005 and 0019 came with the starter kit, now istack.

## When to write one
When a choice shapes how other code is built and would be easy to undo by accident without knowing why: a new outside service, a new kind of data, a rule every feature must follow. A setting, a field name or a timeout goes in `decisions.md` only.

## How
1. Copy the template to the next number, `NNNN-short-title.md`, and add a row above.
2. Log the decision in `decisions.md` too, ending with "(ADR NNNN)".
3. When a later decision changes a record, edit it: new status, and a dated line under "Changes". One that no longer holds is marked "Replaced by NNNN" and kept.

```
# NNNN. Title in plain words

## Status
Proposed | Accepted, <date> | Replaced by NNNN.

## Context
What we faced, and what made it a choice.

## Decision
What we chose, as short statements.

## Not done, and why

## Changes
- <date>: <what is different now>.

## Consequences
What it costs, and what it makes easy or hard.
```
