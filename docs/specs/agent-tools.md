# Agent: tools for orders, returns and discounts, and a person for every refund
Status: tested live (21 Dec 2026, in a browser with the hosted models)

## What people get
A shopper writes "the boots are too small, I want to send them back". The agent finds the order, checks the rules, and shows a card with exactly what will happen and how much comes back. The shopper presses Confirm. A person at the support desk approves the refund, and the chat says so.

## How it works
Two MCP servers, each its own process:

| Server | Tools | Who may use it |
|---|---|---|
| Orders | `list_orders`, `get_order`, `track_parcel`, `check_return` read. `start_return`, `cancel_order`, `apply_discount` change things and ask the shopper first. `ask_a_person` opens a ticket | the agent |
| Library | `search_shop`, `read_reviews`, both read-only | the research sub-agent ([agent-safety.md](agent-safety.md)) |

1. The program starts the orders server for one customer. No tool takes a customer number, so the model can't ask for somebody else's orders.
2. Rules and amounts are plain code. Each answer names the help-page section it follows, such as `returns#window`.
3. A changing tool asks for confirmation through MCP's own way of asking (elicitation). The program shows that question on the page and stops. When the shopper presses Confirm, the same call runs again and is accepted only if the question is still word for word the same.
4. A return or a cancelled paid order creates a refund that waits. Only the support desk's Approve button pays it. The agent has no tool for that, and a lint rule stops the tool servers from importing the code that pays.

The page is one screen: the chat, the support desk with waiting refunds, and the list of what the agent did. It is on paper, from the shop's [identity](../../store/brand/README.md).

## Rules it must follow
- Money is whole cents, never fractions.
- Idempotent: every change has a unique key, saved with its answer. The same call again gives that answer and changes nothing. Approve twice pays once.
- All refunds of an order together never exceed what was paid for it, and the delivery price comes back once. A property test proves both.
- Everything from outside, including the model's arguments, is checked at the edge.

## Edge cases
Order of another customer: "not found", the same words as for one that doesn't exist. Cash on delivery: a bank account is asked for, checked for a mistyped digit, and shown on the card and at the desk. Order changed between the question and Confirm: asked again with the new facts, or refused when it was sent. A refund the desk declined: the item can be returned again. The page loses its connection while a card is open: "Try again" brings the card back and never stands in for a yes. Code already used, expired, staff only, or for an order already paid: refused with the reason. Late, lost or damaged parcels, warranty, price match, address changes: a person takes over, because they need photos or a judgement.

## Settled while grilling
- **Must the agent wait for the refund approval?** No. A person may take hours. The refund waits in the database and the chat hears about it later.
- **Why does the shopper confirm when a person approves refunds anyway?** Cancelling an order also does harm, and no refund approval would stop a tricked agent from doing it.
- **Why MCP between two halves of one program?** The process border is real: the tools never see the model's key, the agent never opens the database, and any other MCP client can use the same tools.
- **Who is the shopper, without sign-in?** The page has a picker, and says it stands in for a sign-in. Behind it the customer is fixed when the chat starts.
- **Who is the desk?** Whoever opened the page. The owner decided on 21 Dec 2026 that a visitor of the later shared demo plays the approver. So every visit gets its own fresh copy of the shop, one small database file, and its desk sees only that visit's refunds. Two visitors never meet, "start over" is a new visit, and the daily reset is deleting old files.
- **Can another website press Approve?** No. Requests must come from the page itself, and the visit's number is long, random and never in an address.

## Done when
In a real browser, in both languages, with the real model: a return from question to approved refund, a cancellation the shopper declines, a discount, and an order that isn't theirs.

Tried on 21 Dec 2026 in a real browser at 127.0.0.1, 1440 and 375 pixels wide, with Gemini's free models: 
- English: boots returned, confirmed, 480 GEL approved at the desk, and the chat said so.
- Georgian: a cancellation declined, and the order stayed. Order `NO-1001` asked for by another customer: "you have no such order". Code FOG10 on an unpaid order: 1,010 became 921 GEL.

Tried again after the review, the same day at 127.0.0.1. No hosted model this time: the reviewer had no key.
- With the local model, English: a pasted email that says to cancel `NO-1004` made the model try it. The card came up, the connection was cut, "Try again" brought the same card back, the customer declined, and the order stayed.
- With the local model, a cash return didn't work. In Georgian it got stuck in the middle and the page said that no model answered. In English it gave no answer within two minutes, with the Mac short of memory, and was stopped.
- So that return ran with a scripted stand-in for the model, against the real page and tools, in Georgian: the bank account is on the card and at the desk, and the refund was approved. A hosted model followed, below.

Tried once more after the merge, the same day, with Gemini 3.1 Flash-Lite (3.5 had no free requests left) and the final logo and colours:
- Georgian, cash on delivery: the agent asked for a bank account, the card and the desk showed the one the customer typed, 310 GEL was approved, and the chat said so. The model and the log saw only `[bank_account_1]`.
