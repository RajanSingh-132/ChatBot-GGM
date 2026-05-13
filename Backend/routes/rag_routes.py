import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from rag_engine import RAGEngine
from services.conversationsSaver import save_chat
from utils.jwt_handler import decode_access_token

router = APIRouter()
security = HTTPBearer()

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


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


def _sanitize_name(name: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9._-]", "_", name)
    return safe[:120] if safe else "uploaded_pdf"


def _uploads_collection(request: Request):
    mongo = getattr(request.app.state, "mongo", None)
    if mongo is None or mongo.db is None:
        raise HTTPException(status_code=500, detail="Database is not ready.")
    return mongo.db["rag_uploads"]


@router.post("/rag/upload")
async def upload_pdf(
    request: Request,
    file: UploadFile = File(...),
    source_name: str | None = Form(None),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    user_id = _get_user_id(credentials)
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing file name.")

    lower_name = file.filename.lower()
    if not lower_name.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    display_name = (source_name or Path(file.filename).stem).strip()
    display_name = display_name[:80] if display_name else "PDF Document"

    source_id = uuid4().hex[:12]
    source_label = f"user_{user_id}_{source_id}"
    safe_file_name = f"{source_id}_{_sanitize_name(file.filename)}"
    saved_path = UPLOAD_DIR / safe_file_name

    with saved_path.open("wb") as out_file:
        shutil.copyfileobj(file.file, out_file)

    engine = RAGEngine()
    try:
        inserted_chunks = engine.ingest_pdf(
            pdf_path=str(saved_path),
            source_label=source_label,
        )
    except Exception as exc:
        if saved_path.exists():
            saved_path.unlink()
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {exc}") from exc

    inserted_chunks = int(inserted_chunks or 0)

    metadata = {
        "user_id": user_id,
        "source": source_label,
        "display_name": display_name,
        "original_filename": file.filename,
        "stored_filename": safe_file_name,
        "stored_path": str(saved_path),
        "chunks": inserted_chunks,
        "created_at": datetime.utcnow(),
    }
    _uploads_collection(request).insert_one(metadata)

    return {
        "message": "PDF uploaded and indexed successfully.",
        "source": source_label,
        "display_name": display_name,
        "chunks": inserted_chunks,
    }


@router.get("/rag/uploads")
async def list_uploaded_pdfs(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    user_id = _get_user_id(credentials)
    rows = (
        _uploads_collection(request)
        .find({"user_id": user_id}, {"_id": 0, "source": 1, "display_name": 1, "chunks": 1, "created_at": 1})
        .sort("created_at", -1)
        .limit(50)
    )
    uploads = []
    for row in rows:
        created = row.get("created_at")
        uploads.append(
            {
                "source": row.get("source"),
                "display_name": row.get("display_name"),
                "chunks": row.get("chunks", 0),
                "created_at": created.isoformat() if created else None,
            }
        )
    return {"uploads": uploads}


@router.post("/rag/chat")
async def rag_chat(
    request: Request,
    data: RAGChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    user_id = _get_user_id(credentials)
    question = (data.message or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="Message is required.")

    source = (data.source or "").strip()
    if not source:
        latest = _uploads_collection(request).find_one(
            {"user_id": user_id},
            sort=[("created_at", -1)],
        )
        if latest:
            source = latest.get("source", "")

    if not source:
        raise HTTPException(status_code=400, detail="Please upload a PDF first.")

    engine = RAGEngine()
    result = engine.ask(question=question, source=source, top_k=max(1, min(data.top_k, 10)))

    save_chat(user_id, question, result["answer"])
    return {
        "response": result["answer"],
        "source": source,
        "contexts": result["contexts"],
    }
