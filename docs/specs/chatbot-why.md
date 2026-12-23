# Chatbot: "Why this answer"
Status: tested live (21 Dec 2026, in the desktop app's browser with Gemma 4 26B on Cloudflare: English at desktop width, Georgian at desktop and phone width, typed in both alphabets. A passage taken out gave "I don't know" once and another answer three times, and past the demo limit the first answer stayed. Seen with canned answers only: English at phone width, trying again after a failure, and a passage that is no longer found. Not seen at all: the two answers coming from different models)

## What people get
Under every answer, one line that opens. Inside: what was searched for, the passages that were found and how well each fits, which ones the answer cites, and what the model read, wrote, took and cost. A visitor can take a cited passage out with ×, and sees the old and the new answer side by side. That shows in five seconds that the answer really comes from the shop's pages.

## How it works
**The panel.** `POST /api/ask` already does all the work; it now also tells what happened. No extra model call, no second request.

| Shown | Where it comes from |
|---|---|
| Searched for | The text the found passages belong to. When it isn't what was typed, a line says why: Latin letters read as Georgian, or a second search in other words |
| Each of the 5 passages | Its title, its text on a press, how near its meaning is to the question's, from 0 to 1, and its place in the keyword search and in the meaning search |
| Cited | The same number the answer uses. The rest have none |
| Model, time, tokens | From the model's own reply. The whole time is shown beside the model's part |
| Cost | Tokens times the model's list price, for 1,000 answers like this one. Prices sit beside the models in the code and come from [platforms/](../platforms/README.md). When the [gateway](quality-gateway.md) had the reply from an earlier question, the panel says that instead |

**Taking a passage out.** The page sends the same question with the id of one passage: `{"question": ..., "without": "returns#window"}`. The program searches again, leaves that passage out, and answers as it always does: the same limit under which no model is asked, the same check on citations. The page shows both answers side by side, on a phone one under the other. "Put it back" closes the comparison.

## Rules it must follow
- **The free allowance.** A question without a passage is a question: it is counted before anything is searched, by the same limits, per visitor and per day. The panel says so before the press.
- **Validate at the edge.** `without` has to be one of the passages found for this question. Anything else is refused before a model is asked.
- **No made-up numbers.** When a model doesn't report tokens, or has no list price in the code, the panel says that instead of showing 0.
- Text goes on the page as text, never as HTML. Everything shown is from the shop's public pages, or the visitor's own question.
- Works with a keyboard, a screen reader, a phone, and with motion reduced. Every button is at least 44 pixels.

## The look
The shop's own page, not a developer's tool: a panel with a hairline and 4 px corners on the paper ground, the page's typeface and sizes, short sentences instead of labels and values. The line that divides two passages is also the score: the darker part is as long as the passage fits. The one loud moment is the sentence above the two answers.

## Edge cases
- **"I don't know", no model asked:** the panel shows the passages that came closest and says that none fits well enough, so nothing was spent.
- **"I don't know" from the model:** the passages are shown, none is cited, so there is no ×.
- **Limit reached, no model answering, or no connection while asking again:** the message shows where the new answer would be. The first answer stays.
- **Another model answers the second time,** because the first one failed: a line says the two can't be compared fairly.
- **The passage is no longer found for the question,** because the shop's pages changed since: a line says so and to ask the question again. There is no "Try again", which would only cost another question.
- **Pressed twice:** all the buttons that ask wait until the answer is there.

## Settled while grilling
- **Does another passage move up when one is taken out?** No. Only one thing changes between the two answers, so a difference comes from that passage. The model reads the other four.
- **What if the rest fits too badly?** Then the answer is "I don't know" and no model is asked, because that is what the chatbot does with such passages. It costs nothing.
- **Why search again instead of sending the passages back from the page?** The page could then send any text for the model to answer from. Searching takes half a second on the Mac and gives the same passages every time.
- **Is a changed answer proof?** Not always: a hosted model can word the same answer differently. So the page claims only what the code knows: it no longer knows, or it still answers from other passages.
- **Can more than one be taken out?** Not together. Each try is compared with the first answer, which keeps the comparison clear and the calls few.
- **Why places in the two searches, and not their scores?** The approved idea named scores. The two searches are merged by place, and a BM25 score has no upper end, so it means nothing to a reader. The place is what counted.
- **Cost in tetri?** The approved idea said tetri. An answer costs about 0.02 of one, and the exchange rate would be a number that goes stale. So dollars, as the price lists do, for 1,000 answers.
- **Is it honest to show a price when nothing was paid?** Yes, because it says "at list price", as [product.md](../product.md) does for the dashboard.
- **What does it do to the test set?** Nothing. The ranking stays the same, which the search check proves, and the saved answers stay valid.
- **Which hard blocks does this need?** None new. It changes nothing, sends nothing new outside and reads no personal data. The limit is code with a test.
- **A flag (ADR 0005)?** No. It is tested live before the merge.

## Done when
In a real browser, with Gemma 4 26B on Cloudflare, at desktop and phone width, in English and Georgian:
1. An answer's panel shows the search, five passages, the cited ones, model, time, tokens and cost.
2. A question typed in Latin letters shows its Georgian spelling.
3. Taking a passage out shows both answers side by side: once "I don't know", and once an answer from another passage.
4. With the demo limits on, a try past the limit says when to come back, and the first answer stays.
