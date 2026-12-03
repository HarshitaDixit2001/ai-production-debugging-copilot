from sentence_transformers import SentenceTransformer

from app.core.config import settings
from app.retrieval.vector_store import VectorStore


class Retriever:
    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or settings.embedding_model
        self.model = SentenceTransformer(self.model_name)
        self.store = VectorStore()

    def index(self, chunks):
        # Rebuilding replaces the previous index.
        self.store = VectorStore()

        valid_chunks = [
            chunk
            for chunk in chunks
            if isinstance(chunk, dict)
            and isinstance(chunk.get("content"), str)
            and chunk["content"].strip()
        ]

        if not valid_chunks:
            return

        texts = [chunk["content"] for chunk in valid_chunks]

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
        )

        self.store.add(embeddings, valid_chunks)

    def search(
        self,
        query: str,
        top_k: int = 5,
        min_similarity: float | None = None,
    ):
        if not isinstance(query, str) or not query.strip() or top_k <= 0:
            return []

        if not self.store.documents:
            return []

        threshold = (
            settings.retrieval_min_similarity
            if min_similarity is None
            else min_similarity
        )

        if not -1.0 <= threshold <= 1.0:
            raise ValueError("min_similarity must be between -1 and 1")

        query_embedding = self.model.encode(
            query,
            normalize_embeddings=True,
        )

        raw_results = self.store.search(query_embedding, top_k=len(self.store.documents))

        results = []

        for result in raw_results:
            if result["score"] < threshold:
                continue

            document = result["document"]

            results.append(
                {
                    **document,
                    "score": result["score"],
                }
            )

            if len(results) >= top_k:
                break

        return results