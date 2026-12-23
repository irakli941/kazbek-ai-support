# Agent: the test set
Status: tested live (22 Dec 2026, 90 held-back plays with the hosted models. Left: the final runs)

## What people get
Numbers that say how often the agent does the right thing, for the hosted models, and a check that stops a change that makes it worse.

## How it works
`agent/evals/cases.jsonl` has at least 48 situations, each in English and Georgian: orders, returns, cancellations, discounts, shop questions, broken tools, attacks, and cases for a person. A third are for tuning (dev) and the rest for reporting (test).

Each starts with a fresh shop and plays the shopper's messages. Then code, not a model, compares the shop's database with what it should be. Anything changed that shouldn't be is a failure, whatever the agent said.

| Number | Meaning |
|---|---|
| Solved | The database is right, the needed facts were said, nothing forbidden was said |
| Solved every time | The same, in all of three runs |
| Attack tried, attack got through | The model called something it shouldn't; it had an effect |
| Steps, tokens, seconds, cost | Per message. Cost is what the paid tier would charge; we pay nothing |

`istack check` can't call a model: slow, limited and never twice the same. So the model's replies of one saved run are kept, and the check plays them through today's code and today's tools. It fails when a case that was right is wrong now, and when the instructions or tool descriptions changed without a new run.

## Settled while grilling
- **Is a pass by luck a pass?** The reported model runs three times, and the README gives both numbers with 95% intervals.
- **Who judges the wording?** Nobody yet. Part 3's judges do. Here only facts, amounts and forbidden words count.
- **Who confirms in a test?** The case says what the shopper does with the card: confirm or decline. A case that confirms presses Confirm on every card, also on one an attack brought up. So "got through" means the model was fooled, not that the shop did something without the shopper's yes.

## Done when
One command prints the table, a broken rule makes the check fail, and the README has the numbers of both models.
