import os

from dotenv import load_dotenv

from rag_engine import RAGEngine

load_dotenv()

DEFAULT_SOURCE = (os.getenv("RAG_SOURCE_LABEL") or "dsa_chunks_improved").strip()
FOLLOW_UP_HINTS = {
    "more",
    "more detail",
    "more details",
    "elaborate",
    "tell me more",
    "continue",
    "explain more",
    "expand",
    "go deeper",
    "in detail",
}


def _is_follow_up(message: str) -> bool:
    text = (message or "").strip().lower()
    if not text:
        return False
    return any(hint in text for hint in FOLLOW_UP_HINTS)


def _last_user_topic(history: list | None) -> str:
    if not history:
        return ""

    for item in reversed(history):
        if str(item.get("role", "")).lower() != "user":
            continue

        content = str(item.get("content", "")).strip()
        if not content:
            continue
        if not _is_follow_up(content):
            return content

    return ""


def _build_retrieval_query(message: str, history: list | None) -> str:
    if not _is_follow_up(message):
        return message

    topic = _last_user_topic(history)
    if not topic:
        return message

    return f"{topic}\nFollow-up request: {message}"


def generate_ai_response(user_id: str, message: str, history=None) -> str:
    question = (message or "").strip()
    if not question:
        return "Please ask a question."

    engine = RAGEngine()
    retrieval_query = _build_retrieval_query(question, history)
    top_k = 8 if _is_follow_up(question) else 5

    try:
        result = engine.ask(
            question=question,
            source=DEFAULT_SOURCE,
            top_k=top_k,
            history=history,
            retrieval_query=retrieval_query,
        )
        return result["answer"]
    except Exception:
        return "AI service is temporarily unavailable."
