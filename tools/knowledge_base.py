from rag.retriever import Retriever, format_context

_retriever: Retriever | None = None


def _get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever


def search_knowledge_base(query: str) -> str:
    """Tool entry point — returns formatted context with citations."""
    query = (query or "").strip()
    if not query:
        return "Empty query. Ask the user to clarify their question."
    try:
        results = _get_retriever().search(query)
    except FileNotFoundError as e:
        return f"Knowledge base unavailable: {e}"
    return format_context(results)
