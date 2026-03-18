"""
Embedding service for generating vector embeddings using Ollama (bge-m3).
"""

from typing import List, Optional
import requests
import hashlib

from app.config import settings


class EmbeddingService:
    """Service for generating text embeddings using Ollama."""

    def __init__(self):
        base = settings.ollama_base_url.rstrip("/")
        # Ollama embeddings endpoint is always /api/embeddings (base must not already end with /api)
        if base.endswith("/api"):
            self.ollama_url = f"{base}/embeddings"
        else:
            self.ollama_url = f"{base}/api/embeddings"
        self.model = "bge-m3"
        self.dim = 384

    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """
        Generate embedding vector using Ollama.
        """

        if not text or len(text.strip()) < 5:
            return None

        # truncate long inputs
        max_chars = 4000
        if len(text) > max_chars:
            text = text[:max_chars]

        try:
            response = requests.post(
                self.ollama_url,
                json={
                    "model": self.model,
                    "prompt": text
                },
                timeout=30
            )

            response.raise_for_status()

            data = response.json()
            embedding = data.get("embedding")

            if embedding and len(embedding) == self.dim:
                return embedding

            return self._fallback_embedding(text)

        except Exception as e:
            print(f"[EmbeddingService] Embedding generation failed: {e}")
            return self._fallback_embedding(text)

    def _fallback_embedding(self, text: str) -> List[float]:
        """
        Fallback deterministic embedding using hashing.
        """

        text_hash = hashlib.md5(text.encode()).hexdigest()

        embedding = []
        for i in range(0, len(text_hash), 2):
            hex_pair = text_hash[i:i+2]
            num = int(hex_pair, 16) / 255.0
            embedding.append(num * 2 - 1)

        while len(embedding) < self.dim:
            embedding.append(0.0)

        return embedding[:self.dim]

    def batch_embed(self, texts: List[str]) -> List[Optional[List[float]]]:
        """Generate embeddings for multiple texts."""
        results = []

        for text in texts:
            results.append(self.generate_embedding(text))

        return results


# Global singleton instance
embedding_service = EmbeddingService()