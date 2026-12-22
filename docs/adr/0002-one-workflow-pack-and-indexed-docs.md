# 0002. One workflow pack, and docs kept as an indexed wiki

## Status
Accepted, with the starter kit, now istack.

## Context
Two workflow packs bring two sets of plan, review and ship steps that contradict each other. And in the project this kit came from, the decision log alone outgrew what a session can read, so sessions told to "read the docs" silently skipped parts.

## Decision
- **pstack is the only workflow pack.** From any other pack we take single skills, when pstack and Claude Code have nothing for the job and the skill works alone. It is copied into `.claude/skills/` with its licence, so it changes only when we change it.
- **`docs/README.md` is the index.** A task reads `docs/hot.md`, the index, the architecture page and the ADR index, then only the pages its area needs, and searches the log.
- **`docs/hot.md` is the short memory.** Under 3,000 characters, loaded by `CLAUDE.md` in every session: what is being built, what is next, what to watch out for. It points at pages and proves nothing by itself; the page it links to wins.
- **The log is folded, never cut.** When `docs/decisions.md` passes 40,000 characters, its oldest entries move word for word into `docs/decisions/`, and one line for each that still holds stays behind.
- **Upkeep is checked.** `istack docs` fails on a pointer to something missing, an orphan page, a feature or ADR whose status differs between two pages, a stale `hot.md`, or a `CLAUDE.md` grown too long. It warns about outside facts older than 180 days. The `docs-checkup` skill covers whether pages are still true.
- **The files alone are enough.** The walk test in `docs-checkup` sends an agent with no memory through the docs. State lives in them too: a spec's status line says what is left.

## Not done, and why
`hot.md`, the fold and the wider docs lint are ideas from [claude-obsidian](https://github.com/AgriciDaniel/claude-obsidian) (MIT, checked 21 Dec 2026). The plugin itself is left out: it is a 15-skill pack for research notes that would sit beside pstack, and it needs Python.

The walk test and the "changing it also touches" column are ideas from [icm-architect](https://github.com/RinDig/icm-architect) (MIT, checked 21 Dec 2026). Left out: its numbered stage folders and a contract file per folder, made for repeating content work, where our specs and pull requests already do that job; its Python link checker, since ours covers it; and `AGENTS.md` as the main file, until a second kind of agent works here. That one then gets an `AGENTS.md` that says "Read CLAUDE.md first".

## Consequences
Adding a page means adding its row; the test says so when it is forgotten. Copied skills don't update themselves.
