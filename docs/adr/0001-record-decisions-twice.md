# 0001. A log of every decision, and a record for each lasting one

## Status
Accepted, with the starter kit, now istack.

## Context
A log answers "what did we decide that day". It answers "why is the system built this way" badly, because one big choice ends up spread over many entries and later ones reverse earlier ones.

## Decision
- `docs/decisions.md` is the running log: every decision, dated, with its reason.
- `docs/adr/` has one short record per lasting technical choice. It is edited when a later decision changes it, with a dated line, so it always says what holds now.
- `docs/architecture/README.md` describes the system as it is.

## Consequences
Two places to update for a big choice. Those are few, and a new session reads a handful of records instead of the whole log.
