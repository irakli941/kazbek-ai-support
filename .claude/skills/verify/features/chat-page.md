# The chat page

A customer asks about the shop and gets a short answer that names its sources, or "I don't know". "Why this answer" shows what was searched, which passages were found, and what it cost.

## Sub-features
- Answers with numbered sources, in English and Georgian
- Georgian typed in Latin letters
- "I don't know" for what the help pages don't cover
- "Why this answer"
- Taking a cited passage out and comparing both answers

## How to get to it (user POV)
Open http://localhost:8310, pick a language at the top, and type a question or press one of the ready ones. "Why this answer" is under each answer; the × beside a cited passage takes it out.

## Driving it with harness/try
Preconditions: gateway and chatbot are running.

- **A sourced answer:** `harness/heavy harness/try chat-answer`. The answer says 30 days, a mark opens its source, and up to five passages are listed.
- **Georgian:** `harness/heavy harness/try chat-georgian`. The page and the answer are in Georgian and say 30.
- **Latin letters:** `harness/heavy harness/try chat-latin`. "ra girs mitana batumshi?" is answered in Georgian letters with $5, and the page shows how it was read.
- **Not covered:** `harness/heavy harness/try chat-unknown`. "I don't know", with no source marks.
- **Without a passage:** `harness/heavy harness/try chat-without`. Both answers stand side by side; "Put it back" removes the second.

## Gotchas
- Search needs Cloudflare. A `503` with "search" in the chatbot's log is that service, not the answer model.
- The same question again comes from the cache in under a second and costs $0. To make a model answer, ask something new or restart.
- "Why this answer" appears only when the answer is complete, so wait for it, not for the first words.
