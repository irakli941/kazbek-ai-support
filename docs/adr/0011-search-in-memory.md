# 0011. The chatbot searches in memory, without a vector database

## Status
Accepted, 21 Dec 2026. Changed on 22 Dec 2026: the vectors come from Cloudflare and there is no reranker, on the computer as on the live site.

## Context
A chatbot over documents usually comes with a vector database. This shop has 157 passages for each language, and they change only when someone edits a file.

## Decision
- **Keywords:** our own BM25, a few lines, over four-letter pieces of words, because Georgian words change their endings.
- **Meaning:** vectors from bge-m3 on Cloudflare, compared with every passage. The pages' are saved in the repo under a hash of the pages, so an edited page makes them anew. Only the question is sent away.
- **Order:** the two rankings are merged by rank, and the best five are read.
- **Which models** is a setting chosen by measuring. The tables are in [decisions.md](../decisions.md).

## Not done, and why
- **A vector database** (pgvector, Qdrant). Comparing with every passage takes a hundredth of a millisecond. A server to run and keep in step would add work and no speed. It pays from roughly 100,000 passages, or when several programs write to the index.
- **Search models on the computer,** which this page first chose. The question stayed on the computer, and a reranker put the right section first more often. But the live site can't run them, so there were two searches and the numbers were of the one no visitor used; they took 5 GB of disk and 2.5 GB of memory; and the owner wants no model on the Mac.
- **Cloudflare's reranker.** It made Georgian worse: .567 first against .800 without it.

## Consequences
- The chatbot needs a free Cloudflare key, also when another host's model answers. Without Cloudflare there is no search.
- The right section comes first less often than with the reranker: .867 against .933 in English, .800 against .900 in Georgian. Closing that gap is on the list.
- A shop with many more pages would swap the list for a database behind the same `Search` function.
