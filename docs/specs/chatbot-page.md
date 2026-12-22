# Chatbot: the chat page
Status: tested live (21 Dec 2026, in the desktop app's browser at desktop and phone width, with Gemma 4 26B on Cloudflare: an answer with sources, "I don't know", no model answering with "Try again" shown, and "Demo limit reached"; and in its look on paper: answers, a source taken out and no connection, at 1440 and 390 px, in English and Georgian)

## What people get
One page to try the chatbot: ask, read the answer, open its sources. A switch for English or Georgian, and example questions to press.

## How it works
One HTML file, its style and its script, served by the same program as the answers. The colours and the controls come from the shop's [identity](../../store/brand/README.md), on paper. The rest of the style is the page's own, because parts don't share code (ADR 0008). Each answer has numbered marks; pressing one opens the passage it came from, listed under the answer. A small line says which model answered and how long it took, beside the button that opens ["Why this answer"](chatbot-why.md).

For the hosted demo the program counts questions: a limit per visitor per hour and a cap per day for everyone. Past either one, or when the [gateway](quality-gateway.md) has none left for the day, the page says "Demo limit reached" in the visitor's language and when to come back, and no model is called. Both are off when the page runs on your own computer. Setting only one stops the program at the start, because one alone would still let the free allowance run out.

## Rules it must follow
Text from the model or the pages is put on the page as text, never as HTML. The page asks people not to type personal data, and says that Google may read what goes to its free tier. Works with a keyboard, a screen reader, a phone, and with motion reduced.

## Edge cases
Waiting: a visible state, and the button can't send twice. Error: a message with a way to try again. Long answers and long Georgian words wrap.

## Settled while grilling
- **How is a visitor told apart without sign-in?** By network address, hashed with a key made at each start and kept in memory only. People behind one address share a limit, which is fine for a demo.
- **Can a visitor fake another address?** The address comes from the header the host sets, and only when the host is configured. Whatever gets past the visitor limit still meets the daily cap.
- **What does a question cost if it fails?** It counts. Otherwise a failing model could be hammered.

## Done when
Asked live in a real browser in both languages, on desktop and phone width: an answer with sources, an "I don't know", an error state, and "Demo limit reached".
