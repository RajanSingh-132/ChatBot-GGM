import json
import logging
import os
from typing import List

import boto3
from botocore.client import BaseClient
from botocore.exceptions import SSLError
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class EmbeddingClient:
    """Generate embeddings using AWS Bedrock Titan model."""

    MODEL = "amazon.titan-embed-text-v2:0"
    DIMENSIONS = 1024

    def __init__(self):
        self.model = os.getenv("bedrockmodel", self.MODEL)
        self.dimensions = int(os.getenv("EMBEDDING_DIMENSIONS", str(self.DIMENSIONS)))
        self.region = os.getenv("awsregion")
        self.access_key = os.getenv("accesskey")
        self.secret_key = os.getenv("secretaccesskey")
        self.session_token = os.getenv("AWS_SESSION_TOKEN")

        self.client = self._build_client(verify_ssl=True)

        EmbeddingClient.MODEL = self.model
        EmbeddingClient.DIMENSIONS = self.dimensions

    def _build_client(self, verify_ssl: bool) -> BaseClient:
        return boto3.client(
            "bedrock-runtime",
            region_name=self.region,
            aws_access_key_id=self.access_key,
            aws_secret_access_key=self.secret_key,
            aws_session_token=self.session_token,
            verify=verify_ssl,
        )

    def _invoke(self, text: str) -> List[float]:
        payload = {"inputText": text, "dimensions": self.dimensions, "normalize": True}
        response = self.client.invoke_model(
            modelId=self.model,
            body=json.dumps(payload),
            contentType="application/json",
            accept="application/json",
        )
        body = json.loads(response["body"].read())
        embedding = body.get("embedding")
        if embedding is None and body.get("embeddings"):
            embedding = body["embeddings"][0]
        if embedding is None:
            raise ValueError("Bedrock response did not include embedding vector.")
        return embedding

    def get_embedding(self, text: str) -> List[float]:
        text = text.strip().replace("\n", " ")
        if not text:
            raise ValueError("Cannot embed empty text.")

        try:
            return self._invoke(text)
        except SSLError:
            logger.warning("[EMBEDDING] TLS verification failed, retrying with relaxed TLS.")
            self.client = self._build_client(verify_ssl=False)
            return self._invoke(text)

    def get_embeddings_batch(self, texts: List[str], batch_size: int = 50) -> List[List[float]]:
        all_embeddings: List[List[float]] = []
        total = len(texts)
        done = 0

        for i in range(0, total, batch_size):
            batch = texts[i : i + batch_size]
            batch_clean = [t.strip().replace("\n", " ") for t in batch if t and t.strip()]
            for text in batch_clean:
                all_embeddings.append(self.get_embedding(text))
                done += 1
                logger.info(f"[Embedding chunks counting : {done}/{total} Done ]")

        return all_embeddings
