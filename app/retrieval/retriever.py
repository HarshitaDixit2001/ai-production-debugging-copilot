from sentence_transformers import SentenceTransformer

from app.core.config import settings
from app.retrieval.vector_store import VectorStore


class Retriever:
    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.embedding_model
        self.model = SentenceTransformer(self.model_name)
        self.store = VectorStore()

    def index(self, chunks):
        # Rebuilding the knowledge base replaces the old index instead of
        # silently appending duplicate documents on repeated builds.
        self.store = VectorStore()
        if not chunks:
            return

        texts = [chunk["content"] for chunk in chunks]
        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
        )
        self.store.add(embeddings, chunks)

    def search(self, query: str, top_k: int = 5):
        if top_k <= 0 or not self.store.documents:
            return []

        query_embedding = self.model.encode(
            query,
            normalize_embeddings=True,
        )
        results = self.store.search(query_embedding, top_k)

        for result in results:
            document = result["document"]
            result["source"] = document["source"]
            result["chunk_id"] = document["chunk_id"]
            result["content"] = document["content"]
            del result["document"]

        return results
