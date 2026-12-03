import hashlib


class DocumentChunker:
    def __init__(self, chunk_size: int = 500, overlap: int = 50):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")
        if overlap < 0 or overlap >= chunk_size:
            raise ValueError("overlap must be non-negative and smaller than chunk_size")

        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk_document(self, document: dict) -> list[dict]:
        content = document["content"]
        source = document["source"]

        if not isinstance(content, str) or not content.strip():
            return []

        document_id = document.get("document_id") or hashlib.sha256(
            source.encode("utf-8")
        ).hexdigest()

        chunks = []
        start = 0
        chunk_index = 0
        step = self.chunk_size - self.overlap

        while start < len(content):
            end = min(start + self.chunk_size, len(content))
            chunk_content = content[start:end]

            if chunk_content.strip():
                chunks.append(
                    {
                        **document,
                        "document_id": document_id,
                        "chunk_id": chunk_index,
                        "chunk_index": chunk_index,
                        "start_offset": start,
                        "end_offset": end,
                        "content_hash": hashlib.sha256(
                            chunk_content.encode("utf-8")
                        ).hexdigest(),
                        "content": chunk_content,
                    }
                )

            chunk_index += 1
            start += step

        return chunks

    def chunk_documents(self, documents: list[dict]) -> list[dict]:
        chunks = []

        for document in documents:
            chunks.extend(self.chunk_document(document))

        return chunks