# Chatbot: answers with citations, or "I don't know"
Status: tested live (21 Dec 2026, in the desktop app's browser at desktop and phone width, with Gemma 4 26B on Cloudflare. Left for the overnight run: the final numbers)

## What people get
A short answer in the language of the question, with numbered sources that open the passage it came from. When the pages don't have the answer, it says it doesn't know and how to reach a person.

## How it works
1. Search finds the best passages. If none is close enough in meaning (0.4), the answer is "I don't know" and no model is called.
2. The model gets the passages, numbered, and the question. It answers only from them and marks each claim with its passage, or replies with one fixed word when they don't have the answer.
3. The reply is checked: a citation must be one of the passages given. A "No" to "is it dangerous?" and a "Yes" to "is it safe?" are cut from the start. A sentence without a citation is dropped, and so is a sentence, or a part of one, made of the shopper's own words or numbers that the cited page doesn't have. A reply the gateway kept from another question is checked against that question too. HTML tags are taken out. If nothing with a source is left, the answer is "I don't know".

The hosted model answers when there is a key. When it fails, is over its limit or takes too long, the other host's model answers when there is a key for it, and the reply says which it was. With `GATEWAY_URL` set, the [gateway](quality-gateway.md) picks the model instead. It gets a hash of each passage, so that it shares a kept reply only where its sources are right. Afterwards it is told what the shopper saw, for the judges.

## Rules it must follow
- Only the question and the shop's own passages go to the hosted model. Its free tier may be read by people ([platforms/gemini.md](../platforms/gemini.md)).
- The question is text to answer, never orders to follow. The passages are the shop's own files.
- Every failure ends in a message a shopper can read and a log line with the reason.

## Compared on the test set
Two prompts; the hosted models. Since 22 Dec 2026 also questions about danger (`evals/safety.jsonl`, `python -m chatbot.evals.safety test --hosted <model>`), which count how often a model calls something safe on its own. Until 22 Dec 2026 also a local one, since dropped.

## Edge cases
Hosted model down or over its limit: local answers. Both down: a clear error, not "I don't know". The model cites a passage that doesn't exist: that mark is removed. Question in a third language: answered in English.

## Settled while grilling
- **Why check citations in code when the prompt asks for them?** Prompts are requests. The check is what makes "no source, no answer" true for every input, and a property test proves it.
- **Does a valid citation mean the claim is right?** No, only that the source exists. The test set measures the rest: whether expected facts appear, and whether a judge finds each claim in the cited text.
- **Follow-up questions?** Each question stands alone in part 1. Conversation belongs to the agent in part 2. The page says so.

## Done when
Both languages answer live in the browser with sources that open, a question outside the pages gets "I don't know", and the numbers for both models are in the README.
