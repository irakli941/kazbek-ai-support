# Runbooks

Steps for running the live system. Written when the thing they describe goes live, and corrected each time one is used.

| When | Page |
|---|---|
| You publish the demo site or roll it back | [deploy-the-site.md](deploy-the-site.md) |
| You publish the live chat or stop it | [deploy-the-chat.md](deploy-the-chat.md) |
| You measure the numbers for the READMEs | [run-the-measurement.md](run-the-measurement.md) |
| The demo's model or look changed, and the READMEs' films are old | [record-the-readme-films.md](record-the-readme-films.md) |
| You grade the chatbot's saved answers | [grade-the-answers.md](grade-the-answers.md) |
| You publish the public copy of the repo, a rule stops it, or something private got out | [publish-the-public-copy.md](publish-the-public-copy.md) |
| A key or private data got out | [a-leak.md](a-leak.md) |

Before the first real user there is a page for each of: deploy and roll back, restore a backup (tried once), rotate each secret, and each outside service being down.

## The first five minutes, whatever broke
1. Read the error tracker and the server logs around that time.
2. Check the service's status page.
3. Could people get something wrong, or twice? Pause that part first, then look for the cause.
4. Write down what happened, when, and what you did. Personal data or a leaked secret makes it a security incident: rotate the secret, and tell the owner at once.
