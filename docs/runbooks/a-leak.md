# A key or private data got out

Used last: never. Written on 23 Dec 2026.

## 1. Stop it
- **A key:** make a new one, put it where the old one was, then delete the old one at its service.

| Key | Where to change it | Where it goes |
|---|---|---|
| Gemini | https://aistudio.google.com/apikey | `chatbot/.env`, and any other part's `.env` that has it |
| Cloudflare, models | https://dash.cloudflare.com/profile/api-tokens | the same files |
| Cloudflare, publishing | the same page | `site/.env` ([deploy-the-site.md](deploy-the-site.md)) |
| The owner's pass | `harness/owner-pass new` | by itself; then `harness/owner-pass open` in each browser |
| The gateway's key | any long random text | `GATEWAY_KEY` in `quality/.env` and in the parts that call it |

- **The live site gives away something:** take it offline ([how](deploy-the-site.md#take-it-offline)).
- **Something private is in the public repo:** [make it private and publish anew](publish-the-public-copy.md#something-private-got-out). A key in it is changed first.

The owner does the steps on GitHub, Google and Cloudflare. Claude never sees a key.

## 2. Find out who is affected
- **Visitors:** a visit's chat is deleted a day after it began, and holds only what that visitor typed. The live chat stores no questions. Nothing ties either to a person.
- **Money:** look at the day's cost on the demo and at the usage pages of Cloudflare and Google.

## 3. Tell them
Visitors can't be reached one by one, because we don't know who they are. Say on the page what happened, when, and what they should do.

## 4. Keep it from happening again
Write down what happened in [decisions.md](../decisions.md), and add the test or the rule that would have stopped it.
