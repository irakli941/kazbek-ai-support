# Chatbot: search
Status: tested live (22 Dec 2026, on the chat page's address on the Mac, with Cloudflare's search: English, Georgian, Georgian in Latin letters, and a question the pages can't answer. The second search is off)

## What people get
The right passage of the shop's pages for a question in either language, even when the shopper's words are not the page's words.

## How it works
1. The pages and products become passages.
2. A keyword search (BM25, our own few lines) and a meaning search (embeddings) each rank the passages.
3. The two rankings are merged by rank (reciprocal rank fusion).
4. The best five go to the answer. When no page is close to the question in meaning, no model is asked.

Until 22 Dec 2026 two models on the computer did the meaning search and a last reranking. Now the live chat's search is the only one, with Cloudflare's bge-m3 and no reranker.

**Georgian in Latin letters** ("ra girs mitana"). Many Georgians type this way, each a little differently: წ is "w" or "ts", ხ is "x" or "kh". Before the search, a question in Latin letters is checked: does it look more like the shop's Georgian pages written in Latin letters, or like its English ones? If Georgian, it is turned into Georgian letters. One Latin letter can stand for two Georgian ones, so the spelling that looks most like the shop's Georgian wins. Names such as Trail Club stay as they are. The answer comes in Georgian letters.

**A second search.** When the best passage scores under a limit, the question is rewritten once by the answer model in the words a help page would use, and searched again. The better of the two results is used, and the first one when the rewriting fails. It stays only if it beats the baseline on the test set.

A Georgian question searches the Georgian passages, plus the English ones that have no Georgian version. An English question searches the English ones.

The pages' vectors are saved in the repo and compared in memory, without a vector database ([ADR 0011](../adr/0011-search-in-memory.md)).

## Rules it must follow
No model runs on the computer. The question goes to Cloudflare to be searched, and nothing else does.

## Compared on the test set, each at least two ways
| Choice | Options |
|---|---|
| Passage | one section; whole page |
| Page title in the passage | with; without |
| Keywords in Georgian | whole words; pieces of words, because Georgian endings change |
| Embedding model | multilingual-e5-small; bge-m3; Qwen3-Embedding-0.6B |
| Search | keywords; meaning; both |
| Reranker | none; bge-reranker-v2-m3; gte-multilingual-reranker-base |
| Languages searched | the question's, with the English-only pages; all |
| Georgian in Latin letters | nothing; a plain letter table; the table with the likeliest spelling; the chat model |
| Second search | none; a rewritten question when the first finds too little |

## Edge cases
An empty or very long question is refused before the search. A question that mixes English and Georgian words in Latin letters goes to whichever it looks like more, and a word the English pages use counts for English. A single word has to look clearly Georgian. A few short English questions are still misread ([decisions.md](../decisions.md)).

## Settled while grilling
- **Hit rate at what depth?** At 1 and 5. The answer sees the best 5, so 5 is the one that limits it. MRR is over the first 10.
- **What counts as a hit when a question needs two sections?** Any one of them for hit rate and MRR. Recall counts all.
- **Isn't a whole page always a hit more often?** Yes, it covers more. So its cost is shown beside it: how much text the answer model has to read.

- **Were the Latin-letter questions made by the same table that reads them?** No, that would only test the table against itself. They were typed by hand, in the different ways people do it.
- **Why not always let the chat model convert?** It costs a call before every such search, and search would stop working without a model. It is in the comparison.
- **Can a rewritten question smuggle something in?** It is only searched with. The answer model still gets the shopper's own question.

## Done when
The comparison is in `docs/decisions.md`, the winner is the default, and live questions in both languages find the right page.
