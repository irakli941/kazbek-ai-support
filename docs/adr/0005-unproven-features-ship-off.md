# 0005. Unproven features merge switched off

## Status
Accepted, with the starter kit, now istack.

## Context
Some features can only be tested for real with an account or approval we don't have yet. Keeping them on a long-lived branch makes the merge harder every day; switching them on unproven shows users something that may not work.

## Decision
- Such a feature is built, tested with the outside service faked at the network edge, and merged behind a flag that is off for everyone.
- A flag can be on for named accounts, so a feature is proven on our own test account first.
- It is switched on in its own PR, which records the live test in the spec and in `docs/product.md`.

## Consequences
Flags must be cleared. One that stays off for long is a candidate for deletion.
