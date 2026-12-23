# Publish the public copy

Used last: 22 Dec 2026, the first publish (commit `b9a6aea` of the public repo).

The public repo is `irakli941/kazbek-ai-support`, a copy of `main` without history ([ADR 0018](../adr/0018-the-public-repo-is-a-copy-without-history.md), [spec](../specs/public-copy.md)).

## Publish
Claude runs it from the repo's folder, on `main`, after a merge that changes what a visitor sees. The owner can run it too.

```bash
harness/publish
```

It takes this Mac's `main` ([ADR 0020](../adr/0020-one-repo-on-github.md)), builds the copy, runs the rules and pushes one commit. If there is no public repo, it makes one, but only for the owner. Nothing new on `main` means no commit.

Afterwards open the repo in a window that isn't signed in, and look at the README, its pictures and its numbers.

## A rule stops it
Nothing was pushed. The line names the file, the line, the cause and the fix. Fix it on a branch, merge, and publish again.

- **A page is not UTF-8:** save it as UTF-8. Its private lines can't be taken out otherwise.
- **A private detail or a dead link:** say it without the detail, or end the line with `<!-- private -->`.
- **A page only for the workshop:** add its path to `LEFT_OUT` in `harness/publish`, and mark its row in the index private.
- **A key:** it is in the workshop's history now. Change the key at its service first, then take it out.

## After the first publish
Done on 22 Dec 2026. Again only if the public repo is ever made anew. With `gh`, signed in as the owner:

1. Description, the demo's link and the topics.
2. Secret scanning and push protection: `gh api -X PATCH repos/irakli941/kazbek-ai-support -f 'security_and_analysis[secret_scanning][status]=enabled' -f 'security_and_analysis[secret_scanning_push_protection][status]=enabled'`
3. Private vulnerability reports: `gh api -X PUT repos/irakli941/kazbek-ai-support/private-vulnerability-reporting`
4. The branch rule for `main`: no forced push, no deleting. Nothing else, or publishing stops working.
5. The preview picture, `docs/readme/social.jpg`: Settings, Social preview. GitHub has no command for it.
6. Open the repo in a window that isn't signed in.

## Something private got out
1. Make the public repo private at once: `gh repo edit irakli941/kazbek-ai-support --visibility private --accept-visibility-change-consequences`. The owner runs it.
2. A key: change it at its service. Hiding it is not enough.
3. Add a rule to `harness/publish` that would have caught it, with a bad and an allowed sample in `harness/selftest`.
4. The owner deletes the public repo, and publishes again into a new one of the same name: its history starts clean.
