# The owner's pass
Status: tested live (22 Dec 2026, 22:48: with the pass, 12 chat questions in a row and 7 confirm requests and a message to the agent were taken. Without it, from the same address, both refused. The owner's Chrome has it)

The live demo lets each visitor ask the chat 10 questions an hour and send the order agent 6 messages an hour. The owner, and the tests run from the owner's computer, count as one visitor and kept running into it. The owner asked for no such limit (22 Dec 2026).

## What people get
- **The owner's browser and our live tests** have no hourly limit, and don't use up the day's 300 questions or 100 visits meant for visitors.
- **Every other visitor** has the limits as before.
- **The owner can start 1,000 visits a day,** because each is a stored copy of the shop.
- **The $0.50 a day is for everybody,** the owner too. It is the one that guards the bill.

## How it works
1. `harness/owner-pass new` makes 256 random bits, keeps them in `~/.config/kazbek/owner-pass`, which only this user can read, and gives them to the site's Worker as its secret `ownerPass`.
2. `harness/owner-pass open` opens a small local page in the browser. It posts the pass to `POST /api/owner` and lands on the site. The browser keeps the pass for a year in a cookie that no script can read and that is sent to this site only.
3. For each request the site's Worker compares the cookie with its secret. The owner's requests go on to `kazbek-chat` and `kazbek-agent` under the host name `kazbek-owner`, without the cookie. The two have no public address, and a visitor's request always has the site's own host name, so nobody else can claim it. A header would not do: an older site Worker passes on any header a visitor makes up.
4. A test script sends the same cookie, read from the file.

## Rules it must follow
- The pass is never in the repo, the page's code, an address, a log or a screenshot.
- No secret set, or one cut short, means nobody is the owner.
- A lost or leaked pass: `harness/owner-pass new`, and the old one is worth nothing. At worst it let a stranger spend the day's $0.50 and start 1,000 visits a day.

## Settled while grilling
- **Why not leave out the owner's network address?** It changes, everybody on the same Wi-Fi would share it, and it is personal data.
- **Why not a sign-in?** One person needs it, and a sign-in is a page, a password and a way to lose it.
- **Why not a link with the pass in it?** Links end up in history, logs and chats.
- **Which hard blocks does this need?** None new. The pass lives outside the repo, and nothing prints it.

## Done when
Live: with the pass, the eleventh chat question and the seventh message to the agent in an hour are answered. Without it, from the same address, they are refused. Written down with the date.
