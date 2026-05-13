import logging
import os
from pathlib import Path

from semantic_store import SemanticStore

logger = logging.getLogger(__name__)


def bootstrap_json_knowledge() -> None:
    should_bootstrap = os.getenv("RAG_BOOTSTRAP_JSON", "true").strip().lower()
    if should_bootstrap not in {"1", "true", "yes", "on"}:
        logger.info("[RAG] JSON bootstrap disabled.")
        return

    backend_dir = Path(__file__).resolve().parent.parent
    default_json = backend_dir / "dsa_chunks_improved.json"

    json_path = Path(os.getenv("RAG_BOOTSTRAP_JSON_PATH", str(default_json))).expanduser()
    if not json_path.exists():
        logger.warning(f"[RAG] Bootstrap JSON file not found: {json_path}")
        return

    source_label = os.getenv("RAG_SOURCE_LABEL", json_path.stem).strip() or json_path.stem
    store = SemanticStore()

    existing = store.collection.count_documents({"source": source_label}, limit=1)
    if existing:
        logger.info(f"[RAG] Source '{source_label}' already indexed. Skipping bootstrap ingest.")
        return

    inserted = store.ingest_json_file(json_path=str(json_path), source_label=source_label)
    logger.info(f"[RAG] Bootstrap ingest complete. Inserted {inserted} chunks for source '{source_label}'.")
