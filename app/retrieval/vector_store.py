import numpy as np


class VectorStore:
    def __init__(self):
        self.embeddings = []
        self.documents = []

    def add(self, embeddings, documents):
        if len(embeddings) != len(documents):
            raise ValueError("Embeddings and documents must have equal lengths")

        self.embeddings.extend(embeddings)
        self.documents.extend(documents)

    def search(self, query_embedding, top_k: int = 5):
        if top_k <= 0 or not self.embeddings:
            return []

        query = np.asarray(query_embedding, dtype=np.float32).reshape(-1)

        if not np.all(np.isfinite(query)):
            return []

        query_norm = np.linalg.norm(query)

        if query_norm == 0:
            return []

        scores = []

        for index, embedding in enumerate(self.embeddings):
            vector = np.asarray(embedding, dtype=np.float32).reshape(-1)

            if vector.shape != query.shape or not np.all(np.isfinite(vector)):
                continue

            vector_norm = np.linalg.norm(vector)

            if vector_norm == 0:
                continue

            similarity = float(
                np.dot(query, vector) / (query_norm * vector_norm)
            )

            if np.isfinite(similarity):
                scores.append((similarity, self.documents[index]))

        scores.sort(key=lambda item: item[0], reverse=True)

        return [
            {
                "score": score,
                "document": document,
            }
            for score, document in scores[:top_k]
        ]