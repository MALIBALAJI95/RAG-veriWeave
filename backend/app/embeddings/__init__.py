"""Embedding model exports (lazy-loading heavy local SentenceTransformer dependencies)."""

from backend.app.embeddings.base import BaseEmbeddings
from backend.app.embeddings.cloudflare_embeddings import CloudflareEmbeddings

__all__ = ["BaseEmbeddings", "CloudflareEmbeddings", "SentenceTransformerEmbeddings"]


def __getattr__(name: str):
    """Lazily load SentenceTransformerEmbeddings only when explicitly requested."""
    if name == "SentenceTransformerEmbeddings":
        from backend.app.embeddings.sentence_transformer import SentenceTransformerEmbeddings

        return SentenceTransformerEmbeddings
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
