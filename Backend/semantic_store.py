import logging
import os
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from pypdf import PdfReader

from embedding_client import EmbeddingClient
from mongo_client import MongoDBClient

load_dotenv()

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
MIN_CHUNK_LENGTH = 50


class SemanticStore:
    """PDF -> chunks -> embeddings -> Zsave collection."""

    COLLECTION_NAME = "Zsave"

    def __init__(self, mongo_client: Optional[MongoDBClient] = None, embedding_client: Optional[EmbeddingClient] = None):
        self.mongo = mongo_client or MongoDBClient()
        if self.mongo.client is None:
            self.mongo.connect_with_retry()

        self.collection = (
            self.mongo.zsave_collection
            if self.mongo.zsave_collection is not None
            else self.mongo.db[self.COLLECTION_NAME]
        )
        self.embedder = embedding_client or EmbeddingClient()

    def ingest_pdf(self, pdf_path: str, source_label: Optional[str] = None) -> int:
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        label = source_label or os.path.basename(pdf_path)
        pages = self._extract_pages(pdf_path)
        chunks = self._chunk_pages(pages)

        if not chunks:
            logger.warning("[STORE] No text chunks extracted from PDF.")
            return 0

        texts = [c["text"] for c in chunks]
        embeddings = self.embedder.get_embeddings_batch(texts)

        documents = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            documents.append(
                {
                    "source": label,
                    "pdf_path": pdf_path,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "page_number": chunk["page"],
                    "text": chunk["text"],
                    "embedding": embedding,
                    "char_count": len(chunk["text"]),
                }
            )

        result = self.collection.insert_many(documents)
        inserted = len(result.inserted_ids)
        logger.info(f"[STORE] Inserted {inserted} chunks into '{self.COLLECTION_NAME}'")
        return inserted

    def _extract_pages(self, pdf_path: str) -> List[Dict[str, Any]]:
        pages = []
        reader = PdfReader(pdf_path)
        for page_num, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append({"page": page_num, "text": text})
        return pages

    def _chunk_pages(self, pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        flat_segments: List[Dict[str, int]] = []
        full_text = ""

        for p in pages:
            start = len(full_text)
            full_text += p["text"] + "\n\n"
            end = len(full_text)
            flat_segments.append({"start": start, "end": end, "page": p["page"]})

        total_chars = len(full_text)
        step = CHUNK_SIZE - CHUNK_OVERLAP
        chunks = []

        for i in range(0, total_chars, step):
            chunk_text = full_text[i : i + CHUNK_SIZE].strip()
            if len(chunk_text) < MIN_CHUNK_LENGTH:
                continue

            mid = i + len(chunk_text) // 2
            page_num = self._char_to_page(mid, flat_segments)
            chunks.append({"text": chunk_text, "page": page_num})

        return chunks

    @staticmethod
    def _char_to_page(char_pos: int, segments: List[Dict[str, int]]) -> int:
        for seg in segments:
            if seg["start"] <= char_pos < seg["end"]:
                return seg["page"]
        return segments[-1]["page"] if segments else 1
