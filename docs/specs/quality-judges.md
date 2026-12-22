# Quality: judges, and a check on the judges
Status: tested live (21 Dec 2026, in the desktop app's browser: the verdict on a live answer within seconds, in both languages. Left for the overnight run: the numbers on the held-back questions)

## What people get
Every answer gets a verdict: do its sources back everything it says? And next to the verdict, how far the judge that gave it can be trusted.

## How it works
**The verdict.** After a part has answered, it tells the gateway what the person saw: `POST /v1/outcomes` with the answer and the sources it rests on. For the chatbot those are the cited passages, for the agent what its tools said. The gateway answers at once, and two judges read it in the background: GLM 4.7 Flash, then gpt-oss-120b unless the first already said no. One "no" is enough. Then the text is gone; only "backed" or "not backed" is kept, with the judge's name.

**The check.** 40 real chatbot answers have labels, made blind by a second model, `claude-fable-5-2` ([decisions.md](../decisions.md)). Each candidate judge gets the same 40 and is compared with the labels:

| Number | Meaning |
|---|---|
| Agreement | Share of answers with the same verdict |
| Cohen's kappa | Agreement beyond chance. With 29 good answers of 40, always saying "backed" agrees 73% of the time and has a kappa of 0 |
| Missed | Bad answers the judge let through, of 11 |
| False alarms | Good answers it called bad, of 29 |

Each with a 95% interval, and once more without the five answers the labeler marked as close calls.

**Compared:** two prompts (list the unsupported claims first; say yes or no at once) on the free models: Gemma 4 26B, GLM 4.7 Flash, gpt-oss-120b, Gemini 3.1 Flash-Lite, Gemini 3.8 Flash. Also two judges together, where one "no" is enough. That needs no extra calls.

**The winner** on 21 Dec 2026, of twelve: that pair with the yes-or-no prompt. 36 of 40, kappa 0.75, and 0.80 without the close calls. The table is in [decisions.md](../decisions.md). The Gemini and local judges wait for the overnight run.

**How the winner is picked,** written down before the numbers: highest kappa on all 40. Within 0.1, the one that misses fewer bad answers, then the cheaper one.

## Rules it must follow
- A failed judgement is tried again after 5, 30 and 120 seconds. Then it is "not judged", with the reason, and never counts as good or bad.
- One dashboard number never mixes verdicts from different judges or pairs.
- The judge has its own daily limit, so judging can't use up what shoppers need.
- Nobody writes "human labels". The labels are a second model's.

## Settled while grilling
- **The judge was picked on the same 40 it is checked on. Isn't that flattering?** A little: the best of several is partly luck. 40 can't be split usefully, 11 bad ones least of all. The page shows the interval, and says so.
- **Does it hold for the agent?** Not shown. The labels are chatbot answers. The dashboard marks the agent's verdicts as unchecked, and the agent's own test set, which code scores, is its real measure.
- **May Gemma judge Gemma?** A model can be kind to itself. All 11 bad answers are GLM's, so the 40 can't show it. A judge from another family wins a tie.
- **A cloud model reads what customers type?** The question isn't sent, only the answer and its sources. The agent's text has marks instead of personal data before it leaves.
- **Which hard blocks does this need?** None.

## Done when
One command prints the table, and a live answer gets its verdict on the dashboard within a minute.
