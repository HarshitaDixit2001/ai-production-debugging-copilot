
import json


class ContextBuilder:
    def build(self, results: list[dict]) -> str:
        if not results:
            return json.dumps(
                {"evidence": []},
                ensure_ascii=False,
                indent=2,
            )

        evidence_records = []

        for index, result in enumerate(results, start=1):
            evidence_records.append(
                {
                    "evidence_id": f"E{index}",
                    "source": result.get("source", "unknown"),
                    "tool": result.get("tool", "knowledge_base"),
                    "chunk_id": result.get("chunk_id", "unknown"),
                    "similarity_score": result.get("score", 0.0),
                    "content": result.get("content", ""),
                }
            )

        return json.dumps(
            {"evidence": evidence_records},
            ensure_ascii=False,
            indent=2,
            default=str,
        )
