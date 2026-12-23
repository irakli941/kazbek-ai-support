# 0003. Strict linting always; a repeated correction becomes a lint rule or a test

## Status
Accepted, with the starter kit, now istack.

## Context
Claude writes the code, so the code base teaches the next change. A rule that lives only in `CLAUDE.md` is read, sometimes forgotten, and the same correction is made again. The kit fits any language, so it can't ship the linter itself.

## Decision
- **Every project has a strict linter and tests.** `istack check` refuses to run when `harness/checks` lacks a "lint" or a "test" line. Which tools is decided at setup. The linter runs at its strictest with warnings as errors, and types are checked where the language has them.
- **Our own rules sit beside the standard ones.** Each message says what is wrong, why, and what to do instead. A test proves each rule fires on a bad sample and stays quiet on an allowed one.
- **The rules every project starts with,** written for its own language and folders. One about a layer the project doesn't have yet waits until it does:
  - Core logic and services never import screens.
  - No import cycles, where the language allows them.
  - Outside services are called only from the services layer, which checks each answer.
  - Anything that must happen in one place (sending, charging, checking permission) can only be called there.
- When the linter can't express a rule, a small script or a test does, as another line in `harness/checks`.
- **Property tests** cover rules that must hold for every input. Break the code on purpose once and watch the property fail.
- **Hard blocks live in `.claude/settings.json`,** not in prose. Its `permissions.deny` list stops the general ones in every project: `--no-verify` and its short form `-n`, force pushes, pushes to `main`, merges outside `istack merge`, `rm -rf`. A deny rule matches the command as Claude writes it, so it is a guardrail, not a security boundary; the hooks in `.githooks/` stay behind it. `git commit -m x -n file` gets past it on purpose: a pattern for it would also refuse a message with ` -n ` in it.
- **Each project adds its own hard blocks.** At setup, and again on every scope change, the grilling asks "which hard blocks does this product need?": real customer data, production databases, paid APIs, messages to real people. Claude answers it, writes each block as a deny rule or a `PreToolUse` hook, and records why in an ADR. None needed is a valid answer, written down the same way.
- **No key gets into a commit.** `.githooks/pre-commit` refuses the keys of the services in its list, private keys, database passwords and `.env` files. A list always misses a service, so it also refuses a random value whose name says `secret`, `token`, `password` or `key`. It reads binary files too. It doesn't run a scanner such as gitleaks, because a guard that needs a program is off on the machine that lacks it; a project that wants one adds a step above the formatting, ending in `|| exit 1`. It leaves out a password at a bare host such as `db`, because that is a container on the same machine.
- **Loosening a check is said out loud.** A PR that changes a guard, ends with fewer tests, or switches off a test or a lint rule has a "Guards changed: <why>" line, or it can't be merged.
- **A fix is proven.** `istack prove` runs the test of a bug fix without the fix, and it has to fail.
- **Formatting is never a review comment.** The commit hook runs the project's formatter (the `format:` line in `harness/checks`) on each file of a commit, through `istack format-staged`; `check format` fails a merge that skipped it.
- **Screen changes show themselves.** `istack check --pr` fails a PR that changes a path listed under `screens:` without a picture or a "No screenshots: <why>" line.

## Consequences
Setup takes longer, because the starting rules are written and proven before the first feature. After that a rule costs a few lines, and the same mistake isn't corrected a third time.

## Changes
- 23 Dec 2026: the formatter runs when something is committed, not after each edit. Claude writes most files through the shell, which the edit hook never sees.
- 23 Dec 2026: a merge's page takes the place of the PR body. `harness/merge` holds it to the same lines, but doesn't count tests or see one switched off inside a file ([0020](0020-one-repo-on-github.md)).
- 23 Dec 2026: the pre-commit hook knows 104 services instead of about ten, compared with gitleaks, and finds the rest by name. A project had found that Cloudflare was missing.
- 22 Dec 2026: the pre-commit hook, `istack prove` and the "Guards changed" line, with rules level 2. A rule no check can hold loads only for its own files, from `.claude/rules/`.
- 21 Dec 2026: hard blocks moved from prose into `.claude/settings.json`, with a project-specific list chosen at setup; the formatter runs after each edit. Ideas from [claude-code-best-practice](https://github.com/shanraisshan/claude-code-best-practice), checked 21 Dec 2026.
