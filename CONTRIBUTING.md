# Contributing

This is one person's portfolio project, so it is not looking for new features. Corrections are welcome: a number that is wrong, a command that fails, a Georgian sentence that reads badly, a question the chatbot answers wrongly.

The owner applies each correction where the work is done, and it arrives here with the next update, because each publish replaces these files.

A way round a safety rule goes to [SECURITY.md](SECURITY.md), not to a public issue.

## Before a pull request
- **Run it.** Each part's README starts it in three commands: [chatbot](chatbot/README.md#try-it), [order agent](agent/README.md#try-it), [quality and cost](quality/README.md#try-it).
- **Run the checks.** [`harness/checks`](harness/checks) lists them, one command a line: the strictest lint, types, tests, the search gate and the agent's saved cases. `istack check` runs them all; each line also runs alone, such as `cd chatbot && uv run pytest -q`.
- **A bug fix starts with a failing test.**
- **A model, a prompt or a way to search is chosen by measuring,** on the practice questions, in English and in Georgian. The table goes in [docs/decisions.md](docs/decisions.md).
- **No badge, table or chart in a README's results is typed.** `harness/readme-numbers` draws them from the saved runs.
- **The docs change in the same pull request** as the code they describe ([docs/README.md](docs/README.md) is the index).

## How the project decides
[CLAUDE.md](CLAUDE.md) has the working rules, and [docs/adr/](docs/adr/README.md) the lasting choices with their reasons.
