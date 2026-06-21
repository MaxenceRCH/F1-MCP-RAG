from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from typing import Iterable, List

try:
    import chromadb
except ImportError:  # Allows compile/import before dependencies are installed.
    chromadb = None

from rag.embeddings import get_embedding_function

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
CHROMA_DIR = PROJECT_ROOT / "rag" / "chroma_db"
COLLECTION_NAME = "f1_strategy_knowledge"


def read_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def read_document(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return read_pdf(path)
    return path.read_text(encoding="utf-8", errors="ignore")


def iter_documents(data_dir: Path = DATA_DIR) -> Iterable[Path]:
    extensions = {".pdf", ".txt", ".md"}
    if not data_dir.exists():
        return []
    return (
        path
        for path in data_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in extensions
    )


def split_text(text: str, chunk_size: int = 1200, overlap: int = 180) -> List[str]:
    normalized = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if len(normalized) <= chunk_size:
        return [normalized] if normalized else []

    chunks: List[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        candidate = normalized[start:end]
        paragraph_break = candidate.rfind("\n\n")
        sentence_break = candidate.rfind(". ")
        if end < len(normalized):
            cut = paragraph_break if paragraph_break > chunk_size // 2 else sentence_break
            if cut > chunk_size // 2:
                end = start + cut + 1
                candidate = normalized[start:end]
        chunks.append(candidate.strip())
        if end >= len(normalized):
            break
        start = max(0, end - overlap)
    return [chunk for chunk in chunks if chunk]


def stable_id(path: Path, index: int, content: str) -> str:
    digest = hashlib.sha1(f"{path}:{index}:{content}".encode("utf-8")).hexdigest()
    return digest


def ingest(data_dir: Path = DATA_DIR, chroma_dir: Path = CHROMA_DIR) -> int:
    if chromadb is None:
        raise RuntimeError("chromadb is not installed. Run `pip install -r requirements.txt` first.")
    chroma_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_dir))
    collection = client.get_or_create_collection(
        COLLECTION_NAME,
        embedding_function=get_embedding_function(),
        metadata={"description": "F1 regulations, reports, and strategy knowledge"},
    )

    ids: List[str] = []
    documents: List[str] = []
    metadatas: List[dict] = []

    for path in iter_documents(data_dir):
        text = read_document(path)
        for index, chunk in enumerate(split_text(text)):
            ids.append(stable_id(path, index, chunk))
            documents.append(chunk)
            metadatas.append(
                {
                    "source": str(path.relative_to(PROJECT_ROOT)),
                    "filename": path.name,
                    "chunk": index,
                }
            )

    if not documents:
        return 0

    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    return len(documents)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest F1 documents into ChromaDB.")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--chroma-dir", type=Path, default=CHROMA_DIR)
    args = parser.parse_args()
    count = ingest(args.data_dir, args.chroma_dir)
    print(f"Ingested {count} chunks into {args.chroma_dir}")


if __name__ == "__main__":
    main()
