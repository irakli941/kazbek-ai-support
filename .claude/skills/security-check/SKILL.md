---
name: security-check
description: Check the whole app against the security checklist, fix what is safe to fix, and tell the owner in plain words what is still open. Use when the owner types /security-check, asks whether the app is safe, or is about to launch or let real people in. For one change, use /security-review instead.
---

# Security check

The whole app against `docs/architecture/security.md`, on the newest `main`. The code and the live app are the evidence.

Try things only on our own app, with test accounts and made-up data. Read live settings; leave them as they are.

1. **Scan the code with Anthropic's Claude Security,** first, while the owner is there to answer its question: `/claude-security scan this whole repository at medium effort`. Don't point it to our page: a mistake there could hide a hole. Tell the owner that they can walk away once it runs, if the session is in auto mode.
   - No `claude-security` skill: run `claude plugin install claude-security@claude-plugins-official`, ask the owner to type `/reload-plugins` and `/security-check` again, and stop there. Still missing after that counts as can't be installed.
   - Leave the checkout alone until the report is written. Then read its verification status and its Coverage section: a part it didn't read is an open gap. If the scan stopped, ask the owner to type `/claude-security continue the scan`.
   - It can't be installed or run, or the owner says no: send a fresh subagent the repo's path and this only: "Read-only. Find ways a stranger, or a customer with an account, could see or change what isn't theirs, get in as someone else, or read a secret. For each, give the file and line and the exact request." The report then says that the full scan is still to do, and why.
2. **Correct what the page already says.** Every sentence and filled row is a claim: compare it with the code and the live app, and fix each one that is no longer true. Look first for parts described as planned, off or not live yet, and for parts of the app the page never mentions. A page the project wrote its own way keeps its shape and everything in it that is true; if it has no checklist, add the "Checklist" section from [istack's page](https://github.com/irakli941/istack/blob/main/docs/architecture/security.md) below it, and point to the page's own rows instead of repeating them. Where it was wrong about who is trusted or what is protected, read that code again yourself, because the scan may have believed it. Done when you have checked every claim on the page.
3. **List the ways in.** Find every route, webhook, form, job and API in the code, and fill "What we protect" and "Who might attack, and where requests come in". Done when each one in the code has a row that says how we know who is calling.
4. **Walk the checklist, row by row.** For each rule, find where the code or a setting holds it and write that under **How**. Then prove it and write the test, the try or the dated look under **Proof**. A test counts once you have seen it fail with the protection taken out. Where most of the app shares one protection, look for the place that skips it. A rule this app has no use for gets `not needed: <why>`.
5. **Go deeper where a mistake hurts most.** For the parts this app has, read the whole chapter of the standard linked under the checklist and answer every level 1 and 2 requirement against the code, level 3 too when the app handles payments itself or holds sensitive data:
   - sign-in and access: V6, V7 and V8, plus V9 for signed tokens and V10 for signing in through another service;
   - payments: V2, and every step from the price to the paid order;
   - customer data: V14, plus V5 for uploads.

   What is missing is a finding. A requirement this app depends on becomes a row. Name the chapters in the "Last full check" line.
6. **Look for known holes in the packages** the app ships with, using the package tool's own audit command or [osv-scanner](https://google.github.io/osv-scanner/). Serious means rated high or critical (7.0 or more), or reported as malware. For each one, find out whether this app can reach it. A check that couldn't run is an open gap, not a pass.
7. **Show that each hole is real,** the scan's and your own: a test that fails because of it, the request made against a test copy of the app, or, for a key or a setting, a look at it. One you can't show and can't rule out is still open: it goes under "Known gaps" as not confirmed, with how bad it would be.
8. **Fix what you found,** the worst first, each in its own small merge with a test that failed before the fix. These go to the owner instead, in `docs/owner-todo.md` with exact steps: anything that needs their password, payment or account, deletes data, signs people out or changes a live setting. A leaked key is one: it has to be replaced at the service it opens, today.
9. **Bring the page up to date in one merge.** Every row has How and Proof, or `not needed: <why>`, or stands under "Known gaps" with how bad it is and what would close it. Write the date and the commit in the "Last full check" line. This page goes to the public repo (ADR 0018), so a line about a hole that is still open ends with `<!-- private -->` until it is closed.
10. **Tell the owner,** in a few plain lines without jargon:
   - whether real people can come in now. "Yes" takes no serious hole open and every row proven, `not needed` or a known gap that isn't serious. Otherwise "not yet", and what is missing;
   - what was wrong and is fixed, and what the page said that was no longer true;
   - what is still open, and what could happen because of it;
   - what only they can do.

   Say "I found no serious hole", never "the app is secure". An app that handles payments itself or holds sensitive data also needs a security expert, so say that when it applies.

Done when every row is answered, every serious hole is fixed or on the owner's list, and the owner has the report.
