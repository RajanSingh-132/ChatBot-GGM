import logging
import os
import time
from typing import Optional

import certifi
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

load_dotenv()

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class MongoDBClient:
    """MongoDB client focused on the RAG embedding collection."""

    ZSAVE_COLLECTION = os.getenv("RAG_COLLECTION", "Zdata")

    def __init__(self, uri: Optional[str] = None, db_name: Optional[str] = None, max_retries: int = 5, retry_delay: int = 2):
        self.uri = uri or os.getenv("MONGO_URI")
        self.db_name = db_name or os.getenv("DB_NAME")
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None
        self.zsave_collection: Optional[Collection] = None

    def _build_client(self, allow_invalid_certs: bool = False) -> MongoClient:
        return MongoClient(
            self.uri,
            tls=True,
            tlsCAFile=certifi.where(),
            tlsAllowInvalidCertificates=allow_invalid_certs,
            retryWrites=True,
            retryReads=True,
            serverSelectionTimeoutMS=20000,
            connectTimeoutMS=20000,
            socketTimeoutMS=30000,
            maxPoolSize=10,
            minPoolSize=2,
        )

    @staticmethod
    def _is_tls_cert_error(exc: Exception) -> bool:
        message = str(exc).lower()
        return "certificate verify failed" in message or "certificate_verify_failed" in message

    def connect_with_retry(self):
        if not self.uri or not self.db_name:
            raise ValueError("MONGO_URI and DB_NAME must be set.")

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info("[MONGO] Connecting to database")
                self.client = self._build_client(allow_invalid_certs=False)

                try:
                    self.client.admin.command("ping")
                except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
                    if not self._is_tls_cert_error(exc):
                        raise
                    logger.warning("[MONGO] TLS verification failed, retrying with relaxed TLS.")
                    self.client = self._build_client(allow_invalid_certs=True)
                    self.client.admin.command("ping")

                self.db = self.client[self.db_name]
                self.zsave_collection = self.db[self.ZSAVE_COLLECTION]
                self._create_indexes()
                logger.info("[MONGO] Connected")
                return

            except (ConnectionFailure, ServerSelectionTimeoutError) as exc:
                if attempt == self.max_retries:
                    raise RuntimeError("Could not connect to MongoDB after retries") from exc
                time.sleep(self.retry_delay)

    def _create_indexes(self):
        if self.zsave_collection is None:
            raise RuntimeError("RAG collection is not initialized.")
        self.zsave_collection.create_index("source", name="idx_source")
        self.zsave_collection.create_index("ingested_at", name="idx_ingested_at")
        self.zsave_collection.create_index("created_at", name="idx_created_at")
        self.zsave_collection.create_index([("source", 1), ("chunk_index", 1)], name="idx_source_chunk")

    def close(self):
        if self.client is not None:
            self.client.close()
