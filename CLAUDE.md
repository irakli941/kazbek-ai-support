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
- **Claude builds and decides; the owner sets direction.** Research, decide, log it with the reason in `docs/decisions.md`, and go on.
- **What needs the owner's hands** (passwords, codes, payments, legal terms, a phone) goes in `docs/owner-todo.md` with the exact steps. Then carry on with whatever isn't blocked.
- **Ask before** deleting real data or messaging real customers.
- **Spec first.** Every feature starts with a short spec in `docs/specs/`.
- **Grill every spec, plan, roadmap or scope change** with the `grilling` skill before the owner sees it. Here you play both sides: ask, look up the facts in `docs/` and the official documentation, and settle each one yourself. Name any conflict with `docs/architecture/` or `docs/adr/`. Always ask "which hard blocks does this need?" too (ADR 0003). Then build.
- **Say exactly how far a thing got,** in the words of `docs/product.md`: planned, built, on, tested live. "Built" is never reported as "works".
- **Done means tested live:** run against the real service or device, end to end, with the date and how it was checked written down.
- **Say what a merge is:** `Kind: feature`, `fix` or `other` in the pull request. `istack merge` refuses a feature with no test or no "Tried:" line, and a fix that isn't proven.
- **Try every change in the running app** before its review, with the project's `verify` skill: the way a person does, with test accounts and made-up data. Once per merge, and again when a fix from the review changes what the app does. Write after "Tried:" what you did and saw. A changed feature updates its page in the skill too.
- **Every merge keeps the docs true.** It updates `docs/hot.md`, `docs/architecture/`, `docs/product.md` and `docs/runbooks/` where it changes what they say, and adds or edits an ADR for a lasting choice (`docs/adr/README.md` says when). Outside research goes in `docs/research/`, a platform's rules in `docs/platforms/`.
- **Measure, don't assume.** A model, prompt, chunk size or search method is chosen by comparing at least two options on the test set, in English and Georgian. The table goes in `docs/decisions.md`. Tune on the `dev` questions only; report the `test` ones.
- **Push back in one line** when a plan, the owner's or yours, works against the goal above. Give the fix and carry on.
- **Trunk-based.** Branch from `main`; merge back as soon as your review is answered. Stacks: at most 3 deep, merged from the bottom.
- **Review before merge.** Run `/code-review` and answer each finding under "## Review" in the pull request. Also ask "does this change make `docs/architecture/security.md` wrong?" and correct it there too. Fix now what loses data or money, opens a hole, or breaks the task. Write the rest down in `docs/hot.md` or a spec ("later:"), or say why not ("dismissed:"). At most two rounds, then make the change smaller. A hole already on `main` gets a small branch of its own.
- **Work lives in the private GitHub repo** (ADR 0021), `origin`: push your branch, open a pull request, merge with `istack merge <n>` in the branch's own worktree. It checks the newest `main` and merges exactly that. Nothing is only on the Mac.
- **`main` changes only through a pull request:** no commit, `git merge` or push on it by hand. The hooks in `.githooks/` and the deny list in `.claude/settings.json` hold this and more: keys, force pushes, `--no-verify`, `rm -rf`, reading `.env`, the owner's other accounts. Don't look for a way round any of them (ADR 0003, ADR 0009).
- **The public repo is a copy of `main` without history** (ADR 0018), so every page must read well to a stranger: no pull request or commit links, no private detail. `check public-copy` holds it. A workshop-only line ends with `<!-- private -->`; a workshop-only page goes in `LEFT_OUT` in `harness/publish`. Claude runs `harness/publish` after a merge that visitors should see, then looks at the repo signed out.
- **Checks run on the owner's Mac** (ADR 0004). Full suites run only through `istack check` or `istack merge`, so they wait their turn; single test files while developing.
- **Unfinished or unproven features merge behind a flag, off** (ADR 0005).
- **Bug fixes start with a failing test.** Commit both, then `istack prove <command that runs the test>` shows that it fails without the fix. Rules that must hold for every input (money, permissions, limits, never doing a thing twice) get a property test beside the examples.
- **Strict linting, always.** The linter runs at its strictest with warnings as errors, and has this project's own rules. An exception has its reason beside it. The commit hook formats what you commit, and `check format` gates the merge.
- **A correction made twice becomes a check, not more text:** a lint rule whose message names the cause and the fix, proven on a bad and an allowed sample, or a test (ADR 0003). A rule no check can hold, about one part of the code, goes in `.claude/rules/<part>.md` with `paths:`, so it loads only there.
- **Watch production yourself:** after each deploy and live test, read the server logs and fix what is real.
- **Free tiers only.** Pick services with a free plan that can't turn into a bill. A paid plan, or a sign-up that asks for a card, goes in `docs/owner-todo.md` with the price and why.
- **The Mac's disk is tight.** Worktrees live outside the repo, in `../ai-support-stack-worktrees/<name>`; remove each one right after its branch merges, with its test database, screenshots and logs. At most 3 builds at once.
- **Never freeze the Mac** (ADR 0010). Heavy jobs (a browser test suite, the measurement run) run one at a time across all threads, through `harness/heavy`, which waits for its turn and for memory. No AI model runs on the Mac, the search models included.
- **Save tokens by hand.** Put `rtk` in front of a command whose long output you only skim (`rtk git log`, `rtk test uv run pytest -q`). Run the plain command when the exact output matters: a failing test, a diff, a complete list, a README's number, and vitest. rtk stays opt-in (`docs/decisions.md`, 22 Dec 2026). One task per session.
- Comments say why, never what. Few of them.
- Keep it small: prefer deleting. No feature, setting or abstraction "for later".

## Talking to the owner
A few plain lines, result first, no jargon. One recommendation, not a menu.

## Which skill when
pstack is the one workflow. A second workflow pack would contradict its plan, review and ship steps (ADR 0002).

| When | Use |
|---|---|
| Any non-trivial work: feature, bug, refactor, slow page | `pstack:poteto-mode`; it picks the playbook |
| A spec, plan, roadmap or scope change | `grilling` |
| A change to what the app does, before its review | `verify`, this project's own |
| Reviewing a diff before merge | `/code-review` |
| A change to sign-in, payments, customer data or a way in | `/security-review` on its branch before the merge, answered like `/code-review` |
| Before a release | `docs-checkup`, then `pstack:maintain-verification-skill`, which tries every feature |
| Before launch, or the owner asks if the app is safe | `security-check`: the whole app, not one change |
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
- Merge: `istack merge <n>`. The checks alone: `istack check --pr <n>`. The list is `harness/checks`.
- Docs only: `istack docs`. The guards only: `istack doctor`, and `harness/selftest` for this project's own
- Update the public repo: `harness/publish`; the check alone: `harness/publish --check` ([runbook](docs/runbooks/publish-the-public-copy.md))
- Which parts of istack are on, and when each was last used: `istack parts`
- A newer istack, only when the owner asks: `istack update`, then a merge of its own.
- `istack` missing on this machine: https://github.com/irakli941/istack-cli#install
- Install: `cd chatbot && uv sync`; for the demo site, `cd site && npm ci`
- Run it: see `chatbot/README.md`
- One test file: `cd chatbot && uv run pytest tests/test_guardrails.py`; in the site, `cd site && npx vitest run tests/orbit.test.ts`
