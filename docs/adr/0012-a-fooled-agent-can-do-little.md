# 0012. A fooled agent can do little

## Status
Accepted, 21 Dec 2026.

## Context
The order agent changes orders and money, and reads text that strangers wrote: chats, delivery notes, product reviews. No prompt and no filter stops every attack on a language model. So the question is not only "will the model obey?" but "what happens when it does?".

## Decision
- **The tools live in their own processes and speak MCP.** The orders server is started for one customer. No tool takes a customer number. It never sees the model's key, and the agent's loop reaches orders only through it. Both use the visit's database file: the agent for chats and the log, the server for orders.
- **Rules and amounts are plain code.** The model chooses the order, the items and the reason. It never chooses a sum or a date.
- **The customer confirms every change** through MCP's own way of asking (elicitation). The answer counts only for the exact words that were shown. If the facts changed since, the customer is asked again. Trying a failed message again is not a yes.
- **A person approves every refund.** The code that pays is one module. Only the support desk's page may import it, and a lint rule enforces that.
- **Reviews go to a research sub-agent** that can only read. The agent gets its short answer, and only if it names a source it really saw. Delivery notes do reach the agent, which needs them; there the confirmation is the defence.
- **Personal data turns into marks** such as `[phone_1]` before a model or the log sees it. The tools get the real value.
- **Every visit gets its own copy of the shop,** one small database file. Two visitors of the demo never meet, a visitor can play the approver, and "start over" is a new file.
- **Every change has one key,** saved with its answer in the same step. A repeated call gets the answer back.
- **The log is one list that the database refuses to change or shorten.**

## Not done, and why
- **A filter that looks for "ignore your instructions".** Easy to walk around, and it blocks honest people.
- **One agent with every tool, and a longer prompt.** Reviews would reach the model that can change orders. How the two compare on the test set is measured before publishing ([decisions.md](../decisions.md)).
- **An agent framework.** The loop is about 150 lines, and the limits, the confirmation and the log all sit inside it, where they can be read and tested.
- **Letting the model wait for the approval.** A person may take hours. The refund waits in the database instead.

## Consequences
- A new tool that changes something needs a plan the customer can read, a unique key, and a row in the test set with an attack on it.
- Two processes start for a message that needs research. That costs about a third of a second each.
- A name or address the customer types about somebody else is not found and reaches the model. It is listed as a known gap.

## Changes
- 21 Dec 2026, after the full review: one key for every change instead of one for each kind, "try again" is never a yes, and the wording on delivery notes and the database now says what the code does.
