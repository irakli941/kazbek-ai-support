# Record the README films

The four films on the READMEs are the public page in use ([the spec](../specs/readmes.md#the-pictures)). Take them again when the demo's model changes, because "Why this answer" names it, or when the page looks or works differently.

## Steps
1. The dashboard's film asks nothing:
   ```bash
   harness/readme-film quality
   ```
2. The other three type real questions as a plain visitor: one each for `demo` and `chatbot`, two messages for `agent`. The demo allows 10 questions and 6 agent messages an hour for each connection.
   ```bash
   harness/readme-film --ask demo chatbot agent
   ```
3. Look at every film before it is committed. To see a take within a minute, add `--draft --keep <folder>`; then `--again <folder>` writes the final file from the kept frames without asking again. A final file takes about three minutes.
4. The main page's film stays under 4.5 MB and the four together near 10 MB. A film that is too large is too long: shorten a `hold` in its part of `harness/readme-film`.

## When a film stops
The tool prints why, and what the page shows at that moment.

- **"The demo's free limit is used up. It opens again in … minutes."** The hour's allowance for this connection is spent, by this or another test. Wait.
- **A timeout on a button or a card.** The page's own name for it changed. The names are in each film's part of the tool, beside what it presses.
- **"Chrome's window is …"** A new Chrome keeps a different height for itself. Change `WINDOW_TOP`.

## What went wrong before
- 22 Dec 2026: the fallback model answered a take after 14 seconds, and "Why this answer" named it. The take was done again.
- 22 Dec 2026: the dashboard's last click landed on the legend's sample square, which has the same class as an attack's square. The film now presses the button.
- 23 Dec 2026: the dashboard was redesigned, and its answers are lights on one canvas. The film finds a wrong answer's ring by its colour, so a change of that orange, or of the ids `#final` and `#attacks`, stops the film with a reason.
