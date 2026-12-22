# 0008. The three parts share the shop's files and nothing else

## Status
Accepted, 21 Dec 2026.

## Context
Each part must run on its own and may become its own public repo, yet all three are about the same shop.

## Decision
- The shop is plain files in `store/`: Markdown pages and JSON. No code, so any part can read it.
- A part finds it through the `STORE_DIR` setting, `../store` by default. Publishing a part means copying `store/` in beside it.
- Parts never import each other. When one needs another, it talks to it over HTTP or MCP, as a stranger would.

## Consequences
A few small helpers may exist twice. That is cheaper than a shared package that would have to be published first.
