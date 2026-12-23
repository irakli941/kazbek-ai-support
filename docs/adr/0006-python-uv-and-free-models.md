# 0006. Python with uv, and free models behind one client

## Status
Accepted, 21 Dec 2026.

## Context
All three parts are AI engineering: embeddings, rerankers, MCP, evals. The people who will judge the work read Python for this, and the open models we need ship with Python code. Nothing may cost money. The owner's Mac has an M4 chip, 16 GB of memory and about 80 GB of free disk. Answers must be good in Georgian, where small models are weak.

## Decision
- **Python 3.13**, one `uv` project per part, each with its own lock file.
- **Strictest checks from the first commit:** ruff with every rule on, mypy strict, import-linter for the layers, pytest with warnings as errors, Hypothesis for rules that hold for every input.
- **FastAPI and one plain HTML page** per screen. No front-end framework or build step for one page.
- **Models are reached through one OpenAI-style HTTP client.** The hosted Gemini free tier and the local MLX server both speak it, so changing model is a setting. Part 3's gateway will slot in at the same place.
- **Hosted first, local as the fallback.** Both are measured on the same questions and both numbers are published.
- **Search models run locally** (sentence-transformers), so search is free, private and repeatable. Which ones is decided by measuring. *Until 22 Dec 2026.*

## Not done, and why
- TypeScript: fine for the page, but the local models and eval tools are a second-class citizen there.
- LangChain or LlamaIndex: they hide the steps this project exists to show and measure.
- Ollama or Docker: one more thing to install by hand. The MLX server installs with `uv` like everything else.

## Consequences
Since 22 Dec 2026 no model runs on the Mac (the owner): the MLX server, the local fallback and the two search models are out of the code, and every model is hosted. The search asks Cloudflare's bge-m3 ([ADR 0011](0011-search-in-memory.md)).
