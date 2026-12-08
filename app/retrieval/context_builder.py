import json
import math
from collections import defaultdict


class ContextBuilder:
    @staticmethod
    def _score(result: dict) -> float:
        score = result.get("score", 0.0)

        if (
            isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not math.isfinite(score)
        ):
            return 0.0

        return float(score)

    def _prioritize(self, results: list[dict]) -> list[dict]:
        """Prioritize the strongest evidence, then balance across tools."""
        groups = defaultdict(list)

        for result in results:
            if not isinstance(result, dict):
                continue

            tool = result.get("tool", "knowledge_base")
            groups[str(tool)].append(result)

        for items in groups.values():
            items.sort(key=self._score, reverse=True)

        prioritized = []

        if not groups:
            return prioritized

        # Start with the strongest evidence overall.
        first_tool = max(
            groups,
            key=lambda tool: self._score(groups[tool][0]),
        )
        prioritized.append(groups[first_tool].pop(0))

        # Distribute remaining evidence across tools.
        while any(groups.values()):
            for tool in sorted(groups):
                if groups[tool]:
                    prioritized.append(groups[tool].pop(0))

        return prioritized

    def build(self, results: list[dict]) -> str:
        if not results:
            return json.dumps(
                {"evidence": []},
                ensure_ascii=False,
                indent=2,
            )

        prioritized = self._prioritize(results)
        evidence_records = []

        for index, result in enumerate(prioritized, start=1):
            evidence_records.append(
                {
                    "evidence_id": f"E{index}",
                    "source": result.get("source", "unknown"),
                    "tool": result.get("tool", "knowledge_base"),
                    "chunk_id": result.get("chunk_id", "unknown"),
                    "similarity_score": self._score(result),
                    "content": result.get("content", ""),
                }
            )

        return json.dumps(
            {"evidence": evidence_records},
            ensure_ascii=False,
            indent=2,
            default=str,
        )
