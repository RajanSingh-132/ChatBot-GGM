import logging
import os
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from groq import Groq

from prompt import build_rag_prompt
from rag_retrival import RAGRetrieval
from semantic_store import SemanticStore

load_dotenv()

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class RAGEngine:
    """End-to-end RAG engine: ingest PDF, retrieve chunks, answer from context."""

    def __init__(
        self,
        store: Optional[SemanticStore] = None,
        retriever: Optional[RAGRetrieval] = None,
        llm_client: Optional[Groq] = None,
    ):
        self.store = store or SemanticStore()
        self.retriever = retriever or RAGRetrieval(
            mongo_client=self.store.mongo,
            embedding_client=self.store.embedder,
        )

        api_key = os.getenv("GROQ_API_KEY")
        self.llm = llm_client or (Groq(api_key=api_key) if api_key else None)
        self.llm_model = os.getenv("RAG_LLM_MODEL", "llama-3.3-70b-versatile")

    def ingest_pdf(self, pdf_path: str, source_label: Optional[str] = None) -> int:
        """Store PDF chunks + embeddings inside MongoDB collection."""
        return self.store.ingest_pdf(pdf_path=pdf_path, source_label=source_label)

    def ask(
        self,
        question: str,
        source: Optional[str] = None,
        top_k: int = 5,
    ) -> Dict[str, Any]:
        chunks = self.retriever.retrieve(query=question, top_k=top_k, source=source)
        if not chunks:
            return {
                "answer": "I could not find relevant content in the stored PDF collection.",
                "contexts": [],
            }

        answer = self._answer_from_context(question=question, chunks=chunks)
        return {"answer": answer, "contexts": chunks}

    def _answer_from_context(self, question: str, chunks: List[Dict[str, Any]]) -> str:
        prompt = build_rag_prompt(question=question, contexts=chunks)

        if self.llm is None:
            return "Groq API key not configured. Retrieval worked, but answer generation is disabled."

        try:
            response = self.llm.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": "Answer strictly from provided context."},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=700,
                temperature=0.2,
            )
            return response.choices[0].message.content.strip()
        except Exception as exc:
            logger.error(f"[RAG] LLM generation failed: {exc}")
            return "Failed to generate final answer, but retrieval succeeded."
