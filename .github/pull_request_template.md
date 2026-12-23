Kind: <!-- feature, fix or other. More than one can fit: "feature, fix".
feature   people can do something new
fix       something worked wrong, and now it doesn't, whatever the title says
other     the rest -->

## Why

## What changed

## Proof
Tried: <!-- what you did in the running app with the `verify` skill, and what you saw. A feature needs this line. When it can't be tried: "Not tried: <why>". -->

<!-- Then how far it is: built, or tested live (docs/product.md says what each means). -->

## Review
<!-- Run /code-review, then one line for each finding:
- fixed: <what>
- later: <what, and where it is written down>
- dismissed: <what, and why>
With none: No findings -->

<!-- Three more lines, each only when it applies:
No test: <why>            a feature that no test can check.
No failing test: <why>    a bug fix no test can catch. Otherwise run `istack prove`.
Guards changed: <why>     a changed check, hook, deny rule or linter setting, or a test that is gone. -->

## Screenshots
<!-- When the PR changes something people see: the changed screens from the running app. If none can be taken, write "No screenshots:" and why, on its own line. `istack check` looks for it. -->
