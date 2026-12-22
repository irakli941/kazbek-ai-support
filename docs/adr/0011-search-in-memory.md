# 0011. The chatbot searches in memory, without a vector database

## Status
Accepted, 21 Dec 2026.

## Context
A chatbot over documents usually comes with a vector database. This shop has 157 passages for each language, and they change only when someone edits a file.

## Decision
- **Keywords:** our own BM25, a few lines, over four-letter pieces of words, because Georgian words change their endings.
- **Meaning:** vectors from a local model in one numpy array, compared with every passage. They are cached on disk under the text and the model's exact version, so an edited page is read again and nothing else is.
- **Order:** the two rankings are merged by rank, and a local reranker reads the best ten.
- **Which models** is a setting chosen by measuring. The tables are in [decisions.md](../decisions.md).

## Not done, and why
- **A vector database** (pgvector, Qdrant). Comparing with every passage takes a hundredth of a millisecond. A server to run and keep in step would add work and no speed. It pays from roughly 100,000 passages, or when several programs write to the index.
- **An embedding service.** The question would leave the computer just to be searched, and search would stop when the service does.

## Consequences
- Starting takes a few seconds and about 2.5 GB of memory, for the two search models.
- The reranker costs about half a second a question on the Mac. It is the slowest step, and it stays because it wins the most.
- A shop with many more pages would swap the array for a database behind the same `Index` class.
