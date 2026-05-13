import logging
import math
from typing import Any, Dict, List, Optional

from embedding_client import EmbeddingClient
from mongo_client import MongoDBClient

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class RAGRetrieval:
    """Retrieve the most relevant chunks from MongoDB using cosine similarity."""

    def __init__(
        self,
        mongo_client: Optional[MongoDBClient] = None,
        embedding_client: Optional[EmbeddingClient] = None,
    ):
        self.mongo = mongo_client or MongoDBClient()
        if self.mongo.client is None:
            self.mongo.connect_with_retry()

        self.collection = (
            self.mongo.zsave_collection
            if self.mongo.zsave_collection is not None
            else self.mongo.db[MongoDBClient.ZSAVE_COLLECTION]
        )
        self.embedder = embedding_client or EmbeddingClient()

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        source: Optional[str] = None,
        min_score: float = 0.0,
    ) -> List[Dict[str, Any]]:
        query = (query or "").strip()
        if not query:
            raise ValueError("Query cannot be empty.")

        query_embedding = self.embedder.get_embedding(query)

        filter_query: Dict[str, Any] = {}
        if source:
            filter_query["source"] = source

        projection = {
            "_id": 0,
            "source": 1,
            "pdf_path": 1,
            "json_path": 1,
            "chunk_index": 1,
            "page_number": 1,
            "title": 1,
            "summary": 1,
            "keywords": 1,
            "text": 1,
            "embedding": 1,
        }
        docs = list(self.collection.find(filter_query, projection))
        if not docs:
            logger.warning("[RAG] No stored chunks found for retrieval.")
            return []

        scored: List[Dict[str, Any]] = []
        for doc in docs:
            emb = doc.get("embedding")
            if not emb:
                continue

            score = self._cosine_similarity(query_embedding, emb)
            if score >= min_score:
                row = dict(doc)
                row["score"] = round(score, 6)
                scored.append(row)

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]

    @staticmethod
    def _cosine_similarity(v1: List[float], v2: List[float]) -> float:
        if len(v1) != len(v2):
            return 0.0

        dot = sum(a * b for a, b in zip(v1, v2))
        norm_v1 = math.sqrt(sum(a * a for a in v1))
        norm_v2 = math.sqrt(sum(b * b for b in v2))

        if norm_v1 == 0.0 or norm_v2 == 0.0:
            return 0.0

        return dot / (norm_v1 * norm_v2)
