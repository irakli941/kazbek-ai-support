# ai-support-stack

A portfolio-grade AI support stack for a fictional outdoor shop, in English and Georgian: a knowledge chatbot, an order agent, and a quality and cost layer. It is its owner's portfolio piece, so a working demo, real numbers and explained trade-offs count most.

@docs/hot.md

## Read first
`docs/hot.md`, above, is where work stands. `docs/README.md` is the index to everything we know. Every task:
1. Open `docs/README.md`, then `docs/architecture/README.md` and `docs/adr/README.md`.
2. Open the pages the index names for your task, including `docs/platforms/` for any outside platform it touches, plus every ADR in its area.
3. Search `docs/decisions.md` for your subject (`grep -rn -i <word> docs/decisions.md docs/decisions/`). It is the log, and it grows too long to read whole.

`docs/product.md` is the scope. A task outside it needs the owner's yes first.

## How we work
- **Claude builds and decides; the owner sets direction.** Research, decide, log the decision with its reason in `docs/decisions.md`, and go on. Anything already in the plan needs no yes.
- **What needs the owner's hands** (passwords, codes, payments, legal terms, a phone) goes in `docs/owner-todo.md` with the exact steps. Then carry on with whatever isn't blocked. Work stops only when everything left is on that list.
- **Ask before** deleting real data or messaging real customers.
- **Spec first.** Every feature starts with a short spec in `docs/specs/`.
- **Grill every spec, plan, roadmap or scope change** with the `grilling` skill before the owner sees it. Here you play both sides: ask the questions, look up the facts in `docs/` and the official documentation, and settle each one yourself. Check the plan against `docs/architecture/` and `docs/adr/` and name any conflict. Always ask "which hard blocks does this need?" too (ADR 0003). Then build.
- **Say exactly how far a thing got,** in the words of `docs/product.md`: planned, built, on, tested live. "Built" is never reported as "works".
- **Done means tested live:** run against the real service or device, end to end, with the date and how it was checked written down.
- **Every PR keeps the docs true.** It updates its line in `docs/hot.md`, and `docs/architecture/`, `docs/product.md` and `docs/runbooks/` where it changes what they say, and adds or edits an ADR for a lasting technical choice (`docs/adr/README.md` says when). Outside research goes in `docs/research/`, a platform's rules in `docs/platforms/`.
- **Measure, don't assume.** A model, prompt, chunk size or search method is chosen by comparing at least two options on the test set, in English and Georgian. The table goes in `docs/decisions.md`. Tune on the `dev` questions only; report the `test` ones.
- **Push back in one line** when a plan, the owner's or yours, works against the goal above. Give the fix and carry on with it.
- **Trunk-based.** Branch from `main`; merge back as soon as the checks pass and your own `/code-review` findings are fixed. Stacks are at most 3 PRs deep, each branch already in a PR.
- **Work reaches GitHub through pull requests** (ADR 0015). `origin` is the private workshop. Push your own branch, open a PR, run `istack check --pr <n>`, paste its summary into the body, then `gh pr merge <n> --merge`.
- **`main` changes only through a merged PR.** The deny list in `.claude/settings.json` blocks pushes to `main`, force pushes, `--no-verify`, `rm -rf`, reading `.env` and the owner's other connected accounts; don't look for a way round (ADR 0003, ADR 0009). The `.githooks/pre-push` hook stands behind it.
- **The public repo is a copy of `main` without history** (ADR 0018), so every page must read well to a stranger: no pull request or commit links, no private detail. `check public-copy` holds it. A workshop-only line ends with `<!-- private -->`; a workshop-only page goes in `LEFT_OUT` in `harness/publish`. The owner publishes; Claude runs `harness/publish --check`.
- **Checks run on the owner's Mac** (ADR 0004): `istack check --pr <n>` before every merge, its summary pasted into the PR. Full suites run only that way, so they wait their turn; single test files while developing.
- **Unfinished or unproven features merge behind a flag, off** (ADR 0005).
- **Bug fixes start with a failing test.** Rules that must hold for every input (money, permissions, limits, never doing a thing twice) get a property test beside the examples.
- **Strict linting, always.** The linter runs at its strictest with warnings as errors, and has this project's own rules. An exception is one line, with the reason beside it. The formatter runs on each file Claude edits (`istack format-edited`), and `check format` gates the merge.
- **A correction made twice becomes a check, not more text:** a lint rule whose message names the cause and the fix, proven on a bad and an allowed sample, or a test (ADR 0003).
- **Watch production yourself,** once something is live. After each deploy and live test, read the error tracker and the server logs, fix what is real, and close what is fixed.
- **Free tiers only.** Pick services with a free plan that can't turn into a bill. A paid plan, or a sign-up that asks for a card, goes in `docs/owner-todo.md` with the price and why.
- **The Mac's disk is tight.** Worktrees live outside the repo, in `../ai-support-stack-worktrees/<name>`; remove each one right after its PR merges, with its test database, screenshots and logs. At most 3 builds at once.
- **Never freeze the Mac** (ADR 0010). It has 16 GB, and the owner works on it. Heavy jobs (an eval run, building embeddings, a browser test suite) run one at a time across all threads, through `harness/heavy`, which waits for its turn and for 3 GB of spare memory. No chat model runs on the Mac: every one is hosted (the owner, 22 Dec 2026).
- **Save tokens by hand.** Put `rtk` in front of a command whose long output you only skim: `rtk git log`, `rtk git status`, `rtk ls`, `rtk test uv run pytest -q`, `rtk err uv run ruff check`. Run the plain command when the exact output matters: a failing test, a diff, a search or file list that must be complete, a number for a README, and vitest. rtk stays opt-in, its automatic hook off (`rtk init` is the owner's call). One task per session; start a fresh one for the next. What rtk cuts here: `docs/decisions.md`, 22 Dec 2026.
- Comments say why, never what. Few of them.
- Keep it small. Prefer deleting to adding. No feature, setting or abstraction "for later".

## Talking to the owner
A few plain lines, result first, no jargon. One recommendation, not a menu. A question is one short line.

## Which skill when
pstack is the one workflow. A second workflow pack would contradict its plan, review and ship steps (ADR 0002).

| When | Use |
|---|---|
| Any non-trivial work: feature, bug, refactor, slow page | `pstack:poteto-mode`; it picks the playbook |
| A spec, plan, roadmap or scope change | `grilling` |
| Reviewing a diff before merge | `/code-review` |
| Before a release | `/security-review`, then `docs-checkup` |
| Editing `CLAUDE.md`, a skill, or another page agents follow | `writing-for-agents` |
| The same mistake twice | `pstack:correct`, ending in a lint rule or test |

## Rules that are never broken
1. **Idempotent.** Anything that sends, charges or creates has a unique key. A retry never does it twice.
2. **Save first, process later.** Store an event from outside the moment it arrives, answer, then process it in a job.
3. **Retries with backoff.** An outside service being down delays work; it never loses it.
4. **Respect limits:** each platform's rate limits and terms, and each person's consent.
5. **Failures are visible.** Every job ends as done or failed with a reason someone can read.
6. **Validate at the edge.** Check signatures and parse outside data at the boundary; trust typed data inside.
7. **Parts don't import each other.** They share only `store/`, and none of them changes it (ADR 0008).
8. **No made-up numbers.** Every number in a README comes from a saved run, with its date and model.
9. **No secrets in code, docs, logs or prompts.** Environment variables only, each named in `.env.example`.

## Commands
- All checks before a merge: `istack check --pr <n>`. What it runs is listed in `harness/checks`.
- Docs only: `istack docs`. The guards only: `istack doctor`, and `harness/selftest` for this project's own
- What the public repo would get, checked: `harness/publish --check` ([runbook](docs/runbooks/publish-the-public-copy.md))
- `istack` missing on this machine: https://github.com/irakli941/istack-cli#install
- Install: `cd chatbot && uv sync`; for the demo site, `cd site && npm ci`
- Run it: see `chatbot/README.md`
- One test file: `cd chatbot && uv run pytest tests/test_guardrails.py`; in the site, `cd site && npx vitest run tests/orbit.test.ts`
