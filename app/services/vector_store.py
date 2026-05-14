from __future__ import annotations

from typing import Optional

import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer

from app.config import settings

_model: SentenceTransformer | None = None
_client: chromadb.ClientAPI | None = None


def get_embedding_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def get_chroma_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=settings.CHROMA_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _client


def _collection_name(user_id: str) -> str:
    return f"user_{user_id}"


def add_document_chunks(
    user_id: str, document_id: str, chunks: list[str]
) -> int:
    """Embed and store chunks. Returns number of chunks stored."""
    if not chunks:
        return 0

    model = get_embedding_model()
    client = get_chroma_client()
    collection = client.get_or_create_collection(name=_collection_name(user_id))

    embeddings = model.encode(chunks).tolist()
    ids = [f"doc{document_id}_chunk{i}" for i in range(len(chunks))]
    metadatas = [{"document_id": document_id, "chunk_index": i} for i in range(len(chunks))]

    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=chunks,
        metadatas=metadatas,
    )
    return len(chunks)


def query_documents(
    user_id: str,
    query: str,
    document_id: Optional[str] = None,
    top_k: Optional[int] = None,
) -> list[str]:
    """Query the vector store and return relevant text chunks."""
    if top_k is None:
        top_k = settings.TOP_K_RESULTS

    model = get_embedding_model()
    client = get_chroma_client()

    try:
        collection = client.get_collection(name=_collection_name(user_id))
    except Exception:
        return []

    query_embedding = model.encode([query]).tolist()

    where_filter = {"document_id": document_id} if document_id else None

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=top_k,
        where=where_filter,
    )

    return results["documents"][0] if results["documents"] else []


def delete_document_chunks(user_id: str, document_id: str) -> None:
    """Remove all chunks for a given document."""
    client = get_chroma_client()
    try:
        collection = client.get_collection(name=_collection_name(user_id))
        collection.delete(where={"document_id": document_id})
    except Exception:
        pass
