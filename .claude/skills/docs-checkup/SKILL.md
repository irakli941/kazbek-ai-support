---
name: docs-checkup
description: Check all of docs/ against the code on main and fix what is stale. Use when the owner asks if the docs are up to date, before a release, or before showing the docs to someone outside. Also use its walk test alone after a big change to docs/ or CLAUDE.md, and its fold when `istack docs` says the decision log is long.
---

# Docs checkup

`istack docs` already catches broken pointers, orphan pages and statuses that disagree; run it first and clear its warnings. This is the part that needs judgement: is what the pages say still true?

1. **Find the window.** `docs/architecture/README.md` says the date and PR it was last checked against. List what merged since: `gh pr list --state merged --search "merged:>=<date>" --limit 1000 --json number,title,mergedAt`. No date there yet, or the owner asked for everything: drop `--search` and take every merged PR. With no GitHub repo (ADR 0007), the merges are the PRs: `git log main --first-parent --merges --since=<date>`.
2. **Walk the PRs.** For each one, compare the pages it should have changed with the code on `main`:
   - the spec's `Status:` line and the feature's row in `docs/product.md`, including whether "tested live" has a date and a how;
   - the ADR's status, in the record and in `docs/adr/README.md`;
   - the parts, data, jobs and services in `docs/architecture/README.md`;
   - the runbook for any outside service it touched;
   - `docs/architecture/security.md` and any legal page, if it changed what data we keep or who gets it.

   Done when every PR in the window is either matched by the docs or on your fix list.
3. **Look across pages** for:
   - "planned", "in PR" or "not built" about something already on `main`;
   - two pages that contradict each other: different numbers, limits, names or flag states. Take each number and rule in `docs/platforms/`, `docs/architecture/` and `CLAUDE.md` and grep for it elsewhere;
   - a decision in `docs/decisions.md` since the window that reverses an ADR without a "Changes" line there;
   - an item in `docs/owner-todo.md` that is already done.
4. **Look for parts nobody uses.** `istack parts` says when each skill and command was last used on this machine. For each one that is off or `never` used, find out why: it had no occasion yet, nothing says when to use it, or nobody needs it. Fix the pointer, or propose to the owner to take the part out. An unused part is not a stale page, but the README and `CLAUDE.md` promise it.
5. **Fix the pages in one docs PR.** The code on `main` settles a disagreement. When the code looks wrong rather than the page, leave the page and report the bug.
6. **Run the walk test** below on the fixed pages.
7. **Move the "Checked against" line** to today and the last PR, log the checkup in `docs/decisions.md`, and list in the PR body what was stale. The same kind of staleness for the second time becomes a check: a test, or another line in `harness/checks` (ADR 0003).

## The walk test

Can someone with no memory find their way, start work and report status from the files alone? You know too much to judge that, so a fresh subagent walks it. Pick one planned feature, one finished feature and one outside service from `docs/product.md` and the architecture page, then send it only this, with the blanks filled:

> You know nothing about this project. Read only files in `<repo path>`: no git history, no GitHub, no web. Change nothing. Start at `CLAUDE.md`. For each question give the answer, the file it came from, and every file you opened to get there. Write "not found" rather than guess.
> 1. What is this project, for whom, and what phase is it in?
> 2. You are asked to build <planned feature>. Which pages, rules and records apply, where does the code go, and what proves it is done?
> 3. How far did <finished feature> get, and was it tested live?
> 4. What is being built now, what is left of it, and what waits for the owner?
> 5. <Outside service> changes its API. What in this project does that touch?
> 6. Where do two pages disagree?

It passes when every answer is right, every "not found" is something nobody has decided yet, no two pages disagree, and each file was reached by following a pointer rather than by searching. A failure is fixed by moving, splitting or linking pages, not by adding an explanation of how to read them. Then walk again with a new subagent.

## The fold

Shortens `docs/decisions.md` without losing a word. The entries themselves are never rewritten.

1. Keep the newest 20 entries, or fewer when those alone are over the limit. Move the older ones, word for word and in order, to `docs/decisions/<first date>-to-<last date>.md` (dates as `2027-01-10`), and add its row in `docs/decisions/README.md`.
2. Under `## Still in force, from folded entries`, the first section of `docs/decisions.md`, write one line for each moved decision that still holds, grouped by subject, linking to its entry. Take every number and name from the entry itself. One that a later entry reversed gets no line; one you can't tell gets a line saying so.
3. Prove nothing was lost. Both counts are the same before and after, not counting the "Still in force" heading: `cat docs/decisions.md docs/decisions/2*.md | grep -c '^## '`. And every removed line is in the new file: `git diff docs/decisions.md | grep '^-' | grep -v '^--- a/' | cut -c2- | grep -vxFf docs/decisions/<new file>.md` prints nothing.
4. `istack docs` passes. A pointer from another page to a moved heading now points at the new file.
