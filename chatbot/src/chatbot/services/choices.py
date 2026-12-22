"""The search models we compared, and the ones in use (docs/decisions.md)."""

from chatbot.services.search_models import ModelChoice

EMBEDDERS = {
    "bge-m3": ModelChoice("BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181"),
    "multilingual-e5-small": ModelChoice(
        "intfloat/multilingual-e5-small",
        "614241f622f53c4eeff9890bdc4f31cfecc418b3",
        before_question="query: ",
        before_passage="passage: ",
    ),
    "Qwen3-Embedding-0.6B": ModelChoice(
        "Qwen/Qwen3-Embedding-0.6B",
        "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
        before_question="Instruct: Given a web search query, retrieve relevant passages that "
        "answer the query\nQuery:",
    ),
}
RERANKERS = {
    "bge-reranker-v2-m3": ModelChoice(
        "BAAI/bge-reranker-v2-m3", "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"
    ),
    "gte-multilingual-reranker-base": ModelChoice(
        "Alibaba-NLP/gte-multilingual-reranker-base", "9ba3cad4568fc0c9299265c963d1eb11df23840d"
    ),
}

EMBEDDER = EMBEDDERS["bge-m3"]
RERANKER = RERANKERS["bge-reranker-v2-m3"]
