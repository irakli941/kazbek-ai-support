# The public repo
Status: tested live on 22 Dec 2026: the owner published, and the public repo was opened signed out. It showed one commit by the noreply address, neither left-out page, and its pictures. GitHub's settings are on

## What people get
A public repo, `irakli941/kazbek-ai-support`, that holds the project as it stands on `main` and none of how it got there: no old commits, branches or pull requests. The workshop, with its history, is a private repo ([ADR 0021](../adr/0021-the-private-repo-is-the-workshop-again.md)).

```bash
harness/publish --check     # builds the public copy and runs its rules. Pushes nothing
harness/publish             # makes the copy the public repo's next commit
```

## How it works
1. **The copy** is `git archive` of a commit: only what is committed, so an ignored or untracked file can't get in.
2. **Left out:** `docs/owner-todo.md` and `docs/project-instructions.md`, and in any Markdown file a line that ends with `<!-- private -->`. The list is `LEFT_OUT` in `harness/publish`.
3. **The rules** read every line of the copy and every path. One finding stops the publish before anything is created or pushed.

| Rule | Catches | The fix it names |
|---|---|---|
| Private details | The owner's other product and accounts, a real mail address, a home folder, a link into a private chat, who the pages are meant to impress, a remark about who judged an answer or didn't | Say it without the detail, or mark the line private |
| Dead links | A link into the private repo, and a link to a page that isn't in the copy, written in the line or as a reference (`[x]: path`). Code blocks are examples and are skipped | Take the link out, or mark the line private |
| Not UTF-8 | A Markdown page in another encoding, whose private lines could not be taken out. Every other file is read whatever its encoding | Save it as UTF-8 |
| Keys | The shapes of the common keys, a key-like name with a long value, a `.env` or key file | Take it out and change the key. The match is never printed |

4. **Publishing** fetches `origin`, builds the copy of its `main`, runs the rules, replaces the public repo's files with the copy and commits once: "Kazbek, as of 22 Dec 2026", by the owner's GitHub noreply address. Nothing of a private commit's words goes into the message. Nothing changed means no commit.
5. **Every merge checks it.** `harness/publish --check` is in `harness/checks`, so a private detail or a dead link stops the merge that brings it, not on publishing day.

## Rules it must follow
- **Idempotent** (rule 1): the same `main` published twice is one commit.
- **Failures are visible** (rule 5): a finding names its file, line, cause and fix; a failed git or GitHub step ends the run with its error.
- **No secrets** (rule 9): the key rules run on the exact files that are pushed, and GitHub's push protection stands behind them.
- **The hard blocks stay** ([ADR 0009](../adr/0009-hard-blocks-for-this-project.md)). Claude may not create a repo, and pushes to the public one only through `harness/publish`, since 23 Dec 2026 ([ADR 0018](../adr/0018-the-public-repo-is-a-copy-without-history.md)).

## Edge cases
- **Run twice, or stopped half-way:** the copy and the clone are temporary. The next run starts over and ends in the same place.
- **The public repo doesn't exist yet:** the first run creates it, public and empty, then pushes.
- **Someone changed the public repo by hand,** or merged a pull request there: the next publish replaces its files with the copy, and the change is gone. A correction from a visitor is made in the workshop and arrives with the next publish.
- **A finding on publishing day:** nothing is pushed. Fix it by pull request, merge, then publish.
- **GitHub is down:** nothing is pushed, and nothing is lost. Run it again.

## Settled while grilling
- **Does this fit product.md?** Yes, as its own row under Publishing. The owner asked for a public repo on 22 Dec 2026 and, shown what the history holds, chose a public repo without the history.
- **Does it conflict with an ADR?** With two, both changed in the same merge. [0015](../adr/0015-pull-requests-on-a-private-repo.md) expected each part to get a repo of its own at publishing time; one public repo for the whole stack comes first, and a part can still leave later (ADR 0008). [0009](../adr/0009-hard-blocks-for-this-project.md) said the work goes to one private repo and nowhere else; now a checked copy also goes to one public repo, by the owner's hand. [ADR 0018](../adr/0018-the-public-repo-is-a-copy-without-history.md) records it.
- **Which hard blocks does this need?** None new, and none taken out. The script's own refusal under Claude Code is the guard that keeps the old ones meaning what they say.
- **Why not make the repo public as it is?** The history can't be taken back, and it holds the owner's working notes and account names. No key was found in it (302 commits on every branch and 27 pull requests, searched on 22 Dec 2026).
- **Why not rewrite the history in place?** It needs a forced push, which is blocked, breaks every open branch of the other threads, and leaves the old commits reachable on GitHub by their ids for a while.
- **Why a new name and not a swap?** Other threads push to `irakli941/ai-support-stack` while this is built. A public repo under that name would receive their branches.
- **Which name?** `kazbek-ai-support`: the shop's name, which is also the demo's address, and what the thing is.
- **One commit a publish, or one a merge?** One a publish. A merge's title is written for the workshop and would need the same rules as the files.
- **Will the commits count as the owner's on GitHub?** Yes: GitHub links a commit to an account by its noreply address, `<id>+<login>@users.noreply.github.com` ([GitHub's docs](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-personal-account-on-github/managing-email-preferences/setting-your-commit-email-address)).
- **Do the checks still pass in the copy?** The docs index marks the rows of the two left-out pages private, so no link points at a missing page, and the dead-link rule proves it on every merge.
- **Are the connected accounts' ids private?** `.claude/settings.json` keeps the four ids, because `harness/selftest` proves the blocks by them. An id opens nothing and names nothing; the names are gone from ADR 0009.
- **What does GitHub give a public repo for free?** Secret scanning with push protection, private vulnerability reports and branch protection ([GitHub's docs](https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning)). All three are switched on after the first publish; the branch rule forbids forced pushes and deleting `main`, and nothing else, so publishing still works.

## Done when
1. `harness/selftest` proves each rule on a bad and an allowed sample, and a publish end to end into a throwaway repo: one commit by the noreply address, no second commit for the same `main`.
2. `harness/publish --check` passes on `main`.
3. `harness/publish` has run. The public repo opens signed out, shows one commit, and has neither left-out page.
4. Secret scanning, push protection, private vulnerability reports and the branch rule are on, and the preview picture is set.
