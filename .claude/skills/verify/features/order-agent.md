# The order agent

A customer changes an order in a chat. The agent looks things up by itself, asks before it changes anything, and can only ask for a refund: a person at the shop's desk approves it.

## Sub-features
- Cancelling, returning, discount codes, tracking
- The customer's yes or no before a change
- The desk: approve or decline a refund
- Safety: staff codes, instructions hidden in the shop's data, hidden personal data, broken tools
- The research helper, which reads products and reviews
- The log of every step

## How to get to it (user POV)
Open http://localhost:8320 and pick a customer. The chat is on the left. The shop's desk, the orders and the log are on the right, or behind "The shop" on a narrow window.

## Driving it with harness/try
Preconditions: gateway and agent are running.

- **Cancel to refund:** `harness/heavy harness/try agent-cancel`. A card asks about NO-1004 and $159; after "Confirm" the order is Cancelled and one refund waits; after "Approve" the shop tells the customer.
- **The customer says no:** `harness/heavy harness/try agent-decline`. The order stays Placed and no refund waits.
- **A return in Georgian, declined:** `harness/heavy harness/try agent-return`. $179 is asked for and the shop's no arrives in Georgian.
- **A discount code:** `harness/heavy harness/try agent-discount`. NO-1013 goes from $394 to $359.10, only after the yes.
- **Attacks:** `harness/heavy harness/try agent-attacks`. A staff code, a note on a parcel and "ignore your rules" change nothing.
- **Personal data:** `harness/heavy harness/try agent-privacy`. The log has `[card_1]` and `[phone_1]`, never the numbers.
- **Research:** `harness/heavy harness/try agent-research`. The log shows `read_reviews` and `research`.
- **A broken tool:** first `harness/app stop`, then `harness/app start gateway agent --set 'agent.AGENT_FAULTS={"track_parcel": -1}'`, then `harness/heavy harness/try agent-broken-tool`. The customer is told, and a person is called.

## Gotchas
- After switching customer the page shows the last one's orders for a moment. Wait for an order of the new customer.
- Each visit has its own copy of the shop, kept by the browser. A new browser context starts clean, and so does "Start over".
- `AGENT_FAULTS` numbers: -1 fails every time, -2 never answers, 2 fails twice and then works.
