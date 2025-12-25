"""
Pinecone-based vector store for document chunks.

This mirrors the FAISSStore interface:
- add_chunks(chunks, embeddings)
- search(query_embedding, k, metadata_filters)
- get_stats()
"""

from __future__ import annotations

import logging
import time
from typing import Dict, List, Optional

import numpy as np

logger = logging.getLogger(__name__)


class PineconeStore:
    """Pinecone-based vector store for storing and retrieving document chunks."""

    def __init__(
        self,
        api_key: str,
        index_name: str,
        namespace: str,
        dimension: int,
        cloud: str = "aws",
        region: str = "us-east-1",
        metric: str = "cosine",
        host: Optional[str] = None,
        create_if_missing: bool = True,
    ):
        """
        Initialize Pinecone store.

        Args:
            api_key: Pinecone API key
            index_name: Pinecone index name
            namespace: Namespace for isolating vectors within the index
            dimension: Embedding dimension (must match the index)
            cloud: Serverless cloud ("aws", "gcp", "azure")
            region: Serverless region (e.g. "us-east-1")
            metric: Similarity metric ("cosine", "dotproduct", "euclidean")
            host: Optional index host; if not provided, resolved via describe_index
            create_if_missing: If True, create index when absent
        """
        if not api_key:
            raise ValueError("Missing PINECONE_API_KEY (required for PineconeStore)")
        if not index_name:
            raise ValueError("Missing PINECONE_INDEX_NAME (required for PineconeStore)")

        # Import inside init so Pinecone dependency is optional unless selected.
        from pinecone import Pinecone, ServerlessSpec

        self.dimension = int(dimension)
        self.index_name = index_name
        self.namespace = namespace or "default"
        self.metric = (metric or "cosine").lower()
        self.cloud = cloud
        self.region = region

        self._pc = Pinecone(api_key=api_key)

        if host:
            self._host = host
        else:
            self._host = self._ensure_index_and_get_host(
                ServerlessSpec=ServerlessSpec,
                create_if_missing=create_if_missing,
            )

        self._index = self._pc.Index(host=self._host)

    def _ensure_index_and_get_host(self, ServerlessSpec, create_if_missing: bool) -> str:
        """Ensure index exists and return its host."""
        existing = set(self._pc.list_indexes().names())
        if self.index_name not in existing:
            if not create_if_missing:
                raise ValueError(
                    f"Pinecone index '{self.index_name}' not found and create_if_missing=False"
                )

            logger.info(
                "Creating Pinecone index '%s' (dimension=%s, metric=%s, cloud=%s, region=%s)",
                self.index_name,
                self.dimension,
                self.metric,
                self.cloud,
                self.region,
            )
            self._pc.create_index(
                name=self.index_name,
                dimension=self.dimension,
                metric=self.metric,
                spec=ServerlessSpec(cloud=self.cloud, region=self.region),
            )

            # Wait until ready (best-effort)
            deadline = time.time() + 120
            while time.time() < deadline:
                desc = self._pc.describe_index(self.index_name)
                status = getattr(desc, "status", None) or {}
                ready = status.get("ready") if isinstance(status, dict) else getattr(status, "ready", None)
                if ready is True:
                    break
                time.sleep(2)

        desc = self._pc.describe_index(self.index_name)
        host = getattr(desc, "host", None)
        if not host:
            raise RuntimeError(f"Could not resolve host for Pinecone index '{self.index_name}'")

        # Validate dimension if available
        idx_dim = getattr(desc, "dimension", None)
        if idx_dim and int(idx_dim) != int(self.dimension):
            raise ValueError(
                f"Pinecone index dimension mismatch for '{self.index_name}': "
                f"index={idx_dim}, expected={self.dimension}. "
                f"Fix by using the matching embedding model or create a new index."
            )

        return host

    @staticmethod
    def _normalize_embeddings(embeddings: np.ndarray) -> np.ndarray:
        """L2-normalize embeddings (useful for cosine)."""
        if embeddings.size == 0:
            return embeddings
        norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return embeddings / norms

    @staticmethod
    def _date_to_int(date_str: str) -> Optional[int]:
        """Convert YYYY-MM-DD to integer YYYYMMDD for numeric filtering."""
        try:
            parts = date_str.split("-")
            if len(parts) != 3:
                return None
            yyyy, mm, dd = parts
            return int(yyyy) * 10000 + int(mm) * 100 + int(dd)
        except Exception:
            return None

    @staticmethod
    def _clean_metadata(md: Dict) -> Dict:
        """Remove None values (Pinecone metadata does not accept None)."""
        return {k: v for k, v in md.items() if v is not None}

    @staticmethod
    def _make_id(chunk: Dict) -> str:
        """Stable-ish vector id derived from chunk identity."""
        # Keep it readable but safe for Pinecone.
        doc = str(chunk.get("document_name", "doc")).replace(" ", "_")
        page = chunk.get("page_number", 0)
        para = chunk.get("paragraph_id", 0)
        cidx = chunk.get("chunk_index", 0)
        return f"{doc}|p{page}|para{para}|c{cidx}"

    def add_chunks(self, chunks: List[Dict], embeddings: np.ndarray):
        """
        Add chunks with their embeddings to Pinecone.

        Args:
            chunks: List of chunk dictionaries with content and metadata
            embeddings: numpy array of embeddings (n_chunks, dimension)
        """
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks must match number of embeddings")
        if len(chunks) == 0:
            return

        embeddings = np.asarray(embeddings, dtype=np.float32)
        if embeddings.ndim != 2 or embeddings.shape[1] != self.dimension:
            raise ValueError(
                f"Embedding shape mismatch: got {embeddings.shape}, expected (n, {self.dimension})"
            )

        # Normalize for cosine similarity (safe even if metric differs; still fine).
        embeddings = self._normalize_embeddings(embeddings)

        vectors = []
        for chunk, emb in zip(chunks, embeddings):
            effective_date = chunk.get("effective_date")
            effective_date_int = chunk.get("effective_date_int")
            if effective_date_int is None and isinstance(effective_date, str):
                effective_date_int = self._date_to_int(effective_date)

            md = self._clean_metadata(
                {
                    # Required for retrieval / citations
                    "content": chunk.get("content"),
                    "document_name": chunk.get("document_name"),
                    "page_number": chunk.get("page_number"),
                    "paragraph_id": chunk.get("paragraph_id"),
                    "chunk_index": chunk.get("chunk_index", 0),
                    # Optional filters
                    "jurisdiction": chunk.get("jurisdiction"),
                    "effective_date": effective_date,
                    "effective_date_int": effective_date_int,
                    "document_type": chunk.get("document_type"),
                    "policy_type": chunk.get("policy_type"),
                    "risk_category": chunk.get("risk_category"),
                }
            )

            vectors.append((self._make_id(chunk), emb.tolist(), md))

        # Batch upserts to avoid oversized payloads
        batch_size = 200
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i : i + batch_size]
            self._index.upsert(vectors=batch, namespace=self.namespace)

        logger.info("Upserted %s chunks to Pinecone index '%s' (namespace='%s')", len(chunks), self.index_name, self.namespace)

    def _build_pinecone_filter(self, metadata_filters: Optional[Dict]) -> Optional[Dict]:
        """Convert this project's metadata_filters into a Pinecone filter dict."""
        if not metadata_filters:
            return None

        # Match FAISSStore behavior: if a chunk is missing a metadata field, do NOT exclude it.
        # Pinecone filters are strict by default, so we emulate this with:
        #   (field == value) OR (field does not exist)
        and_conditions: List[Dict] = []

        for key, value in metadata_filters.items():
            if value is None:
                continue

            # Support the intended date behavior: effective_date <= policy_effective_date,
            # while still allowing chunks missing effective_date_int.
            if key == "effective_date" and isinstance(value, str):
                date_int = self._date_to_int(value)
                if date_int is None:
                    continue
                and_conditions.append(
                    {
                        "$or": [
                            {"effective_date_int": {"$lte": date_int}},
                            {"effective_date_int": {"$exists": False}},
                        ]
                    }
                )
                continue

            and_conditions.append(
                {
                    "$or": [
                        {key: {"$eq": value}},
                        {key: {"$exists": False}},
                    ]
                }
            )

        if not and_conditions:
            return None
        if len(and_conditions) == 1:
            return and_conditions[0]
        return {"$and": and_conditions}

    def search(
        self,
        query_embedding: np.ndarray,
        k: int = 5,
        metadata_filters: Optional[Dict] = None,
    ) -> List[Dict]:
        """
        Search for similar chunks in Pinecone.

        Returns a list of dicts compatible with FAISSStore.search().
        """
        query_embedding = np.asarray(query_embedding, dtype=np.float32).reshape(1, -1)
        if query_embedding.shape[1] != self.dimension:
            raise ValueError(
                f"Query embedding dimension mismatch: got {query_embedding.shape[1]}, expected {self.dimension}"
            )

        query_embedding = self._normalize_embeddings(query_embedding)[0]

        pinecone_filter = self._build_pinecone_filter(metadata_filters)
        top_k = max(1, int(k))

        resp = self._index.query(
            vector=query_embedding.tolist(),
            top_k=top_k,
            include_metadata=True,
            namespace=self.namespace,
            filter=pinecone_filter,
        )

        matches = getattr(resp, "matches", None) or resp.get("matches", [])
        results: List[Dict] = []
        for m in matches:
            score = getattr(m, "score", None)
            md = getattr(m, "metadata", None)
            if score is None and isinstance(m, dict):
                score = m.get("score")
                md = m.get("metadata")
            md = md or {}

            content = md.get("content", "")
            chunk_metadata = dict(md)
            chunk_metadata.pop("content", None)

            # Pinecone score is similarity for cosine/dotproduct; we keep compatibility fields.
            relevance_score = float(score) if score is not None else 0.0
            relevance_score = max(0.0, min(1.0, relevance_score)) if self.metric in {"cosine", "dotproduct"} else relevance_score
            distance = float(1.0 - relevance_score) if self.metric in {"cosine", "dotproduct"} else float(0.0)

            results.append(
                {
                    "content": content,
                    "metadata": chunk_metadata,
                    "distance": distance,
                    "relevance_score": relevance_score,
                }
            )

        return results

    def get_stats(self) -> Dict:
        """Get statistics about the Pinecone vector store."""
        try:
            stats = self._index.describe_index_stats(namespace=self.namespace)
            total = getattr(stats, "total_vector_count", None)
            if total is None and isinstance(stats, dict):
                total = stats.get("total_vector_count")
        except Exception:
            total = None

        return {
            "total_chunks": int(total) if total is not None else 0,
            "dimension": self.dimension,
            "store_path": f"pinecone:{self.index_name}:{self.namespace}",
            "provider": "pinecone",
            "index_name": self.index_name,
            "namespace": self.namespace,
            "metric": self.metric,
            "cloud": self.cloud,
            "region": self.region,
        }

