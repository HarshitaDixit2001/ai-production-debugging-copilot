
import logging
import time
from typing import Any

from app.tools.base import (
    ToolDeadlineExceeded,
    check_deadline,
)
from app.tools.code_search import CodeSearchTool
from app.tools.documentation_search import DocumentationSearchTool
from app.tools.incident_history import IncidentHistoryTool
from app.tools.log_search import LogSearchTool
from app.tools.search_utils import is_relevant_evidence

logger = logging.getLogger(__name__)


class EvidenceCollector:
    def __init__(self):
        self.tools = [
            LogSearchTool(),
            DocumentationSearchTool(),
            IncidentHistoryTool(),
            CodeSearchTool(),
        ]
        self.last_tool_runs = []

    @staticmethod
    def _valid_result(result: Any) -> bool:
        if not isinstance(result, dict):
            return False

        content = result.get("content")
        score = result.get("score")

        if not isinstance(content, (str, dict)) or not content:
            return False

        if isinstance(score, bool) or not isinstance(score, (int, float)):
            return False

        if not 0.0 < score <= 1.0:
            return False

        source = result.get("source")
        return isinstance(source, str) and bool(source.strip())

    def collect_with_diagnostics(
        self,
        query: str,
        top_k: int = 5,
        deadline: float | None = None,
    ) -> dict[str, list[dict]]:
        """Collect evidence under an optional shared monotonic deadline."""

        evidence = []
        tool_runs = []

        if not isinstance(query, str) or not query.strip() or top_k <= 0:
            return {"evidence": evidence, "tool_runs": tool_runs}

        candidate_limit = top_k * 5

        for tool in self.tools:
            tool_name = getattr(tool, "name", tool.__class__.__name__)
            start_time = time.perf_counter()

            run = {
                "tool": tool_name,
                "status": "success",
                "duration_ms": 0.0,
                "result_count": 0,
                "accepted_count": 0,
                "error_type": None,
            }

            results = []

            try:
                check_deadline(deadline)

                results = tool.search(
                    query,
                    top_k=candidate_limit,
                    deadline=deadline,
                )

                if not isinstance(results, list):
                    raise TypeError("Investigation tool must return a list.")

                run["result_count"] = len(results)

                # A tool that returned after the deadline is marked timed out,
                # but its completed results can still contribute evidence.
                check_deadline(deadline, results)

            except ToolDeadlineExceeded as exc:
                run["status"] = "timed_out"
                run["error_type"] = type(exc).__name__
                results = exc.partial_results or results
                run["result_count"] = len(results)

            except Exception as exc:
                run["status"] = "failed"
                run["error_type"] = type(exc).__name__

                logger.warning(
                    "Investigation tool failed | tool=%s | error_type=%s",
                    tool_name,
                    type(exc).__name__,
                )

            relevant_results = []

            for result in results:
                if not self._valid_result(result):
                    continue

                try:
                    relevant = is_relevant_evidence(query, result)
                except (TypeError, ValueError, AttributeError):
                    continue

                if relevant:
                    relevant_results.append(result)

            relevant_results.sort(
                key=lambda item: item["score"],
                reverse=True,
            )

            accepted_results = relevant_results[:top_k]
            run["accepted_count"] = len(accepted_results)
            evidence.extend(accepted_results)

            run["duration_ms"] = round(
                (time.perf_counter() - start_time) * 1000,
                2,
            )

            tool_runs.append(run)

            logger.info(
                "Investigation tool completed | tool=%s | status=%s "
                "| duration_ms=%.2f | results=%d | accepted=%d",
                run["tool"],
                run["status"],
                run["duration_ms"],
                run["result_count"],
                run["accepted_count"],
            )

        evidence.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        return {
            "evidence": evidence,
            "tool_runs": tool_runs,
        }

    def collect(
        self,
        query: str,
        top_k: int = 5,
        deadline: float | None = None,
    ) -> list[dict]:
        """Backward-compatible evidence collection interface."""
        result = self.collect_with_diagnostics(
            query=query,
            top_k=top_k,
            deadline=deadline,
        )

        self.last_tool_runs = result["tool_runs"]
        return result["evidence"]
