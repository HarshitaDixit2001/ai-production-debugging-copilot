import numpy as np
import pytest

from app.knowledge.chunker import DocumentChunker
from app.retrieval.vector_store import VectorStore


def test_chunker_preserves_document_metadata_and_offsets():
    chunker = DocumentChunker(chunk_size=10, overlap=2)

    chunks = chunker.chunk_document(
        {
            "source": "logs/payment.log",
            "file_type": "log",
            "content": "0123456789ABCDEFGHIJ",
        }
    )

    assert len(chunks) == 3
    assert chunks[0]["start_offset"] == 0
    assert chunks[0]["end_offset"] == 10
    assert chunks[1]["start_offset"] == 8
    assert chunks[1]["chunk_index"] == 1
    assert chunks[0]["document_id"] == chunks[1]["document_id"]
    assert chunks[0]["content_hash"] != chunks[1]["content_hash"]
    assert chunks[0]["file_type"] == "log"


def test_chunker_rejects_invalid_overlap():
    with pytest.raises(ValueError):
        DocumentChunker(chunk_size=10, overlap=10)


def test_chunker_skips_empty_content():
    chunker = DocumentChunker()

    assert chunker.chunk_document(
        {"source": "empty.log", "content": "  "}
    ) == []


def test_vector_store_skips_zero_vectors():
    store = VectorStore()

    store.add(
        [
            np.array([0.0, 0.0]),
            np.array([1.0, 0.0]),
        ],
        [
            {"source": "zero"},
            {"source": "valid"},
        ],
    )

    results = store.search(np.array([1.0, 0.0]), top_k=5)

    assert len(results) == 1
    assert results[0]["document"]["source"] == "valid"


def test_vector_store_returns_descending_similarity():
    store = VectorStore()

    store.add(
        [
            np.array([0.0, 1.0]),
            np.array([1.0, 0.0]),
        ],
        [
            {"source": "less-relevant"},
            {"source": "most-relevant"},
        ],
    )

    results = store.search(np.array([1.0, 0.0]), top_k=2)

    assert results[0]["document"]["source"] == "most-relevant"
    assert results[0]["score"] >= results[1]["score"]


def test_vector_store_rejects_non_finite_query():
    store = VectorStore()
    store.add([np.array([1.0, 0.0])], [{"source": "valid"}])

    assert store.search(np.array([float("nan"), 0.0])) == []

from app.retrieval.retriever import Retriever


class FakeEmbeddingModel:
    def encode(self, texts, normalize_embeddings=True):
        if isinstance(texts, str):
            return np.array([1.0, 0.0])

        vectors = [
            [1.0, 0.0],
            [0.1, 0.995],
        ]

        return np.array(vectors[:len(texts)])


def test_retriever_rebuild_replaces_existing_index():
    retriever = Retriever.__new__(Retriever)
    retriever.model_name = "test-model"
    retriever.model = FakeEmbeddingModel()
    retriever.store = VectorStore()

    chunks = [
        {"source": "payment.log", "chunk_id": 0, "content": "payment failure"}
    ]

    retriever.index(chunks)
    retriever.index(chunks)

    assert len(retriever.store.documents) == 1


def test_retriever_filters_results_below_similarity_threshold():
    retriever = Retriever.__new__(Retriever)
    retriever.model_name = "test-model"
    retriever.model = FakeEmbeddingModel()
    retriever.store = VectorStore()

    retriever.index([
        {"source": "payment.log", "chunk_id": 0, "content": "payment failure"},
        {"source": "unrelated.log", "chunk_id": 1, "content": "unrelated event"},
    ])

    results = retriever.search(
        "payment failure",
        top_k=5,
        min_similarity=0.8,
    )

    assert len(results) == 1
    assert results[0]["source"] == "payment.log"
    assert results[0]["score"] >= 0.8