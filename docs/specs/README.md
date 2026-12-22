# Specs

One short file per feature, written and grilled before code, and linked from its row in [product.md](../product.md). The status line is updated before a session stops, so the next one can carry on from the file alone.

Template:

````
# <Feature>
Status: draft | grilled | building (branch, what is left) | built (PR) | tested live (date, how)

## What people get
One or two sentences.

## How it works
Steps, data it reads and writes, outside services it calls.

## Rules it must follow
Which rules from CLAUDE.md and docs/platforms/ apply, and how.

## Edge cases
Missing data, no permission, done twice, service down, limit reached...

## Settled while grilling
Each question that changed the spec, the answer, and where it came from.

## Done when
How we prove it live, step by step.
````
