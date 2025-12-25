"""
Vector store for storing and retrieving document embeddings.
"""

import os

from .faiss_store import FAISSStore
from .pinecone_store import PineconeStore
from .embeddings import EmbeddingGenerator

def create_vector_store(embedding_generator: EmbeddingGenerator):
    """
    Create a vector store based on environment configuration.

    Env:
      - VECTOR_STORE_BACKEND: "faiss" (default) or "pinecone"
    """
    backend = (os.getenv("VECTOR_STORE_BACKEND", "faiss") or "faiss").lower().strip()

    if backend == "pinecone":
        return PineconeStore(
            api_key=os.getenv("PINECONE_API_KEY", ""),
            index_name=os.getenv("PINECONE_INDEX_NAME", "appian-knowledge"),
            namespace=os.getenv("PINECONE_NAMESPACE", "default"),
            dimension=embedding_generator.dimension,
            cloud=os.getenv("PINECONE_CLOUD", "aws"),
            region=os.getenv("PINECONE_REGION", "us-east-1"),
            metric=os.getenv("PINECONE_METRIC", "cosine"),
            host=os.getenv("PINECONE_HOST") or None,
            create_if_missing=(os.getenv("PINECONE_CREATE_IF_MISSING", "true").lower() == "true"),
        )

    # Default: local FAISS
    return FAISSStore(
        store_path=os.getenv("VECTOR_STORE_PATH", "data/vector_store"),
        dimension=embedding_generator.dimension,
    )


__all__ = ["FAISSStore", "PineconeStore", "EmbeddingGenerator", "create_vector_store"]



