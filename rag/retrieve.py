from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import List

try:
    import chromadb
except ImportError:  # Allows the app to fall back to local lexical retrieval.
    chromadb = None

from rag.embeddings import get_embedding_function
from rag.ingest import CHROMA_DIR, COLLECTION_NAME, DATA_DIR, ingest, iter_documents, read_document, split_text


@dataclass
class RetrievedChunk:
    content: str
    source: str
    distance: float | None = None


def _collection(chroma_dir: Path = CHROMA_DIR):
    if chromadb is None:
        raise RuntimeError("chromadb is not installed.")
    client = chromadb.PersistentClient(path=str(chroma_dir))
    return client.get_or_create_collection(
        COLLECTION_NAME,
        embedding_function=get_embedding_function(),
        metadata={"description": "F1 regulations, reports, and strategy knowledge"},
    )


def retrieve_context(question: str, k: int = 4) -> List[RetrievedChunk]:
    if chromadb is None:
        return lexical_retrieve(question, k)
    try:
        collection = _collection()
        if collection.count() == 0:
            ingest()
        if collection.count() == 0:
            return []
        result = collection.query(query_texts=[question], n_results=k)
    except Exception:
        return lexical_retrieve(question, k)

    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0] if result.get("distances") else []

    chunks: List[RetrievedChunk] = []
    for index, document in enumerate(documents):
        metadata = metadatas[index] if index < len(metadatas) else {}
        distance = distances[index] if index < len(distances) else None
        chunks.append(
            RetrievedChunk(
                content=document,
                source=metadata.get("source", "unknown"),
                distance=distance,
            )
        )
    return chunks


def lexical_retrieve(question: str, k: int = 4) -> List[RetrievedChunk]:
    query_terms = set(re.findall(r"[a-z0-9]+", question.lower()))
    scored: List[tuple[int, RetrievedChunk]] = []
    for path in iter_documents(DATA_DIR):
        try:
            text = read_document(path)
        except Exception:
            continue
        for chunk in split_text(text):
            terms = set(re.findall(r"[a-z0-9]+", chunk.lower()))
            score = len(query_terms & terms)
            if score:
                scored.append(
                    (
                        score,
                        RetrievedChunk(
                            content=chunk,
                            source=str(path.relative_to(DATA_DIR.parent)),
                            distance=None,
                        ),
                    )
                )
    scored.sort(key=lambda item: item[0], reverse=True)
    return [chunk for _, chunk in scored[:k]]
