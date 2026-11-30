import hashlib
import math
import re

import chromadb


class DeterministicEmbedder:
    def embed(self, text: str) -> list[float]:
        vector = [0.0] * 128
        for token in re.findall(r"[a-zA-ZÀ-ÿ0-9]+", text.lower()):
            digest = hashlib.sha256(token.encode()).digest()
            index = int.from_bytes(digest[:2], "big") % 128
            vector[index] += 1.0
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector] if norm else vector


class PersistentStore:
    def __init__(self, path: str = "./data/chroma"):
        self.embedder = DeterministicEmbedder()
        self.client = chromadb.PersistentClient(path=path)
        self.collection = self.client.get_or_create_collection("rag_documents")

    def ingest(self, chunks) -> int:
        if not chunks:
            return 0
        self.collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            documents=[chunk.text for chunk in chunks],
            embeddings=[self.embedder.embed(chunk.text) for chunk in chunks],
            metadatas=[
                {
                    "document_id": chunk.document_id,
                    "title": chunk.title,
                    "source": chunk.source,
                }
                for chunk in chunks
            ],
        )
        return len(chunks)

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        if self.collection.count() == 0:
            return []
        result = self.collection.query(
            query_embeddings=[self.embedder.embed(query)],
            n_results=min(top_k, self.collection.count()),
        )
        hits = []
        for index, chunk_id in enumerate(result["ids"][0]):
            metadata = result["metadatas"][0][index]
            distance = result["distances"][0][index]
            hits.append(
                {
                    "chunk_id": chunk_id,
                    "document_id": metadata["document_id"],
                    "title": metadata["title"],
                    "source": metadata["source"],
                    "score": 1.0 - float(distance),
                    "text": result["documents"][0][index],
                }
            )
        return hits
