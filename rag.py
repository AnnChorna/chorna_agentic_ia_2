import hashlib
from functools import lru_cache
from pathlib import Path

import chromadb
import chromadb.utils.embedding_functions as embedding_functions

from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import Config


@lru_cache(maxsize=1)
def get_chroma_client():
    return chromadb.PersistentClient(path=str(Config.CHROMA_PATH))


@lru_cache(maxsize=1)
def get_chroma_collection():
    openai_ef = embedding_functions.OpenAIEmbeddingFunction(
        model_name="text-embedding-3-small"
    )

    return get_chroma_client().get_or_create_collection(
        name=Config.COLLECTION_NAME,
        embedding_function=openai_ef,
    )


def load_documents():
    """Завантажує та індексує Markdown-документацію."""

    collection = get_chroma_collection()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=Config.CHUNK_SIZE,
        chunk_overlap=Config.CHUNK_OVERLAP,
    )

    root = Path(Config.DOCUMENTATION_PATH)

    if not root.is_dir():
        raise FileNotFoundError(root)

    existing_ids = set(collection.get(include=[])["ids"])

    documents = []
    metadatas = []
    ids = []

    for path in sorted(root.rglob("*.md")):
        content = path.read_text(encoding="utf-8")
        relative_path = path.relative_to(root)

        for i, chunk in enumerate(splitter.split_text(content)):
            chunk_id = hashlib.sha256(
                f"{relative_path}:{i}:{chunk}".encode("utf-8")
            ).hexdigest()

            if chunk_id in existing_ids:
                continue

            ids.append(chunk_id)
            documents.append(chunk)
            metadatas.append(
                {
                    "source": relative_path.as_posix(),
                    "service": relative_path.parts[0],
                    "chunk_index": i,
                }
            )

    if documents:
        collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
        )

    print(f"New chunks: {len(documents)}")
    print(f"Total chunks: {collection.count()}")


def retrieve_documents(
    query: str,
    k: int = 5,
) -> list[dict]:
    """Виконує семантичний пошук у документації."""

    collection = get_chroma_collection()
    count = collection.count()

    if count == 0:
        return []

    results = collection.query(
        query_texts=[query],
        n_results=min(k, count),
        include=["documents", "metadatas", "distances"],
    )

    return [
        {
            "content": content,
            "source": metadata["source"],
            "service": metadata["service"],
            "distance": distance,
        }
        for content, metadata, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        )
    ]


def documentation_exists(service: str) -> bool:
    collection = get_chroma_collection()
    result = collection.get(
        where={"service": service},
        limit=1,
        include=[],
    )

    return bool(result["ids"])


if __name__ == "__main__":
    load_documents()
