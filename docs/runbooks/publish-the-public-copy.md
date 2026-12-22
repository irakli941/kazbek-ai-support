# Publish the public copy

Used last: not yet.

The public repo is `irakli941/kazbek-ai-support`, a copy of `main` without history ([ADR 0018](../adr/0018-the-public-repo-is-a-copy-without-history.md), [spec](../specs/public-copy.md)).

## Publish
The owner runs it, in their own terminal, from the repo's folder. Claude can't: the script refuses in a Claude Code session.

```bash
harness/publish
```

It fetches `main`, builds the copy, runs the rules and pushes one commit. The first run also creates the public repo. Nothing new on `main` means no commit.

Before asking the owner, Claude runs `harness/publish --check` on an up-to-date `main` and reads its output.

## A rule stops it
Nothing was pushed. The line names the file, the line, the cause and the fix. Fix it in the workshop by pull request, merge, and publish again.

- **A private detail or a dead link:** say it without the detail, or end the line with `<!-- private -->`.
- **A page only for the workshop:** add its path to `LEFT_OUT` in `harness/publish`, and mark its row in the index private.
- **A key:** it is in the workshop's history now. Change the key at its service first, then take it out.

## After the first publish
Once, with `gh`, signed in as the owner:

1. Description, the demo's link and the topics, as on the workshop repo.
2. Secret scanning and push protection: `gh api -X PATCH repos/irakli941/kazbek-ai-support -f 'security_and_analysis[secret_scanning][status]=enabled' -f 'security_and_analysis[secret_scanning_push_protection][status]=enabled'`
3. Private vulnerability reports: `gh api -X PUT repos/irakli941/kazbek-ai-support/private-vulnerability-reporting`
4. The branch rule for `main`: no forced push, no deleting. Nothing else, or publishing stops working.
5. The preview picture, `docs/readme/social.jpg`: Settings, Social preview. GitHub has no command for it.
6. Open the repo in a window that isn't signed in.

## Something private got out
1. Make the public repo private at once: `gh repo edit irakli941/kazbek-ai-support --visibility private --accept-visibility-change-consequences`. The owner runs it.
2. A key: change it at its service. Hiding it is not enough.
3. Add a rule to `harness/publish` that would have caught it, with a bad and an allowed sample in `harness/selftest`.
4. Delete the public repo, and publish again into a new one of the same name: its history starts clean.
