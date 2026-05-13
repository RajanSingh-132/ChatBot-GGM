from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
import os

from rag_engine import RAGEngine
from services.conversationsSaver import save_chat
from utils.jwt_handler import decode_access_token

router = APIRouter()
security = HTTPBearer()
DEFAULT_SOURCE = (os.getenv("RAG_SOURCE_LABEL") or "dsa_chunks_improved").strip()


class RAGChatRequest(BaseModel):
    message: str
    source: str | None = None
    top_k: int = 5


def _get_user_id(credentials: HTTPAuthorizationCredentials) -> str:
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    return user_id


@router.post("/rag/chat")
async def rag_chat(
    data: RAGChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    user_id = _get_user_id(credentials)
    question = (data.message or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="Message is required.")

    source = (data.source or "").strip()
    if not source:
        source = DEFAULT_SOURCE

    engine = RAGEngine()
    result = engine.ask(question=question, source=source, top_k=max(1, min(data.top_k, 10)))

    save_chat(user_id, question, result["answer"])
    return {
        "response": result["answer"],
        "source": source,
        "contexts": result["contexts"],
    }
