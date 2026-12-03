import time
from uuid import uuid4

from app.core.config import settings
from app.knowledge.indexer import KnowledgeBase
from app.retrieval.context_builder import ContextBuilder
from app.services.llm_service import LLMService
from app.tools.evidence_collector import EvidenceCollector
from app.tools.search_utils import (
    evidence_text,
    extract_endpoint,
    is_relevant_evidence,
)


class IncidentAgent:
    def __init__(self):
        self.knowledge_base = KnowledgeBase()
        self.context_builder = ContextBuilder()
        self.llm_service = LLMService()
        self.evidence_collector = EvidenceCollector()

        self.knowledge_base.build()

    @staticmethod
    def _stage(
        name: str,
        status: str,
        start_time: float,
        error_type: str | None = None,
    ) -> dict:
        return {
            "stage": name,
            "status": status,
            "duration_ms": round(
                (time.perf_counter() - start_time) * 1000,
                2,
            ),
            "error_type": error_type,
        }

    def _insufficient_evidence(
        self,
        tool_diagnostics: list[dict] | None = None,
        investigation_id: str | None = None,
        stages: list[dict] | None = None,
    ) -> dict:
        return {
            "investigation_id": investigation_id or str(uuid4()),
            "stages": stages or [],
            "diagnosis": (
                "Insufficient evidence to determine the root cause."
            ),
            "evidence": [],
            "confidence": 0.0,
            "possible_causes": [],
            "recommended_actions": [
                "Collect relevant application logs and error details.",
                "Verify the affected endpoint and recent changes.",
            ],
            "verification_steps": [
                "Reproduce the incident and collect diagnostic evidence."
            ],
            "tool_diagnostics": tool_diagnostics or [],
        }

    def analyze(self, incident: str) -> dict:
        investigation_id = str(uuid4())
        deadline = (
            time.monotonic() + settings.investigation_timeout_seconds
        )
        stages = []
        evidence = []

        # Stage 1: Retrieve knowledge-base evidence.
        started = time.perf_counter()

        try:
            rag_results = self.knowledge_base.search(
                incident,
                top_k=settings.retrieval_top_k,
            )

            if not isinstance(rag_results, list):
                raise TypeError("Knowledge retrieval must return a list.")

            rag_evidence = [
                {
                    "source": item["source"],
                    "tool": "knowledge_base",
                    "chunk_id": item.get("chunk_id", "rag"),
                    "content": item["content"],
                    "score": item.get("score", 0.0),
                }
                for item in rag_results
                if isinstance(item, dict)
                and isinstance(item.get("content"), (str, dict))
                and bool(item.get("content"))
                and isinstance(item.get("source"), str)
            ]

            evidence.extend(
                item
                for item in rag_evidence
                if is_relevant_evidence(
                    incident,
                    item,
                    minimum_score=0.35,
                )
            )

            stages.append(
                self._stage(
                    "knowledge_retrieval",
                    "success",
                    started,
                )
            )

        except Exception as exc:
            stages.append(
                self._stage(
                    "knowledge_retrieval",
                    "failed",
                    started,
                    type(exc).__name__,
                )
            )

        # Stage 2: Collect evidence from independent diagnostic tools.
        started = time.perf_counter()
        tool_diagnostics = []

        try:
            tool_results = self.evidence_collector.collect(
                incident,
                top_k=settings.retrieval_top_k,
                deadline=deadline,
            )

            tool_diagnostics = getattr(
                self.evidence_collector,
                "last_tool_runs",
                [],
            )

            if not isinstance(tool_results, list):
                raise TypeError("Evidence collection must return a list.")

            for result in tool_results:
                if not isinstance(result, dict):
                    continue

                content = result.get("content", "")
                score = result.get("score", 0.0)

                if (
                    not isinstance(content, (str, dict))
                    or not content
                    or isinstance(score, bool)
                    or not isinstance(score, (int, float))
                    or not 0.0 < score <= 1.0
                ):
                    continue

                evidence.append(
                    {
                        "source": result.get("source", "tool"),
                        "tool": result.get("tool", "diagnostic_tool"),
                        "chunk_id": result.get(
                            "chunk_id",
                            result.get(
                                "line",
                                result.get("incident_id", "tool"),
                            ),
                        ),
                        "content": content,
                        "score": score,
                    }
                )

            collection_status = (
                "timed_out"
                if any(
                    run.get("status") == "timed_out"
                    for run in tool_diagnostics
                    if isinstance(run, dict)
                )
                else "success"
            )

            stages.append(
                self._stage(
                    "tool_collection",
                    collection_status,
                    started,
                )
            )

        except Exception as exc:
            stages.append(
                self._stage(
                    "tool_collection",
                    "failed",
                    started,
                    type(exc).__name__,
                )
            )

        # Reject invalid evidence records and scores.
        evidence = [
            item
            for item in evidence
            if isinstance(item.get("score"), (int, float))
            and not isinstance(item.get("score"), bool)
            and 0.0 < item["score"] <= 1.0
        ]

        # Require evidence associated with the requested endpoint.
        query_endpoint = extract_endpoint(incident)

        if query_endpoint:
            matching_endpoint_evidence = [
                item
                for item in evidence
                if extract_endpoint(evidence_text(item))
                == query_endpoint
            ]

            if not matching_endpoint_evidence:
                return self._insufficient_evidence(
                    tool_diagnostics=tool_diagnostics,
                    investigation_id=investigation_id,
                    stages=stages,
                )

            evidence = [
                item
                for item in evidence
                if extract_endpoint(evidence_text(item))
                in (None, query_endpoint)
            ]

        if not evidence:
            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
                investigation_id=investigation_id,
                stages=stages,
            )

        # Stage 3: Build context from validated evidence.
        started = time.perf_counter()

        try:
            context = self.context_builder.build(evidence)

            if not isinstance(context, str) or not context.strip():
                raise ValueError("Evidence context is empty.")

            stages.append(
                self._stage(
                    "context_building",
                    "success",
                    started,
                )
            )

        except Exception as exc:
            stages.append(
                self._stage(
                    "context_building",
                    "failed",
                    started,
                    type(exc).__name__,
                )
            )

            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
                investigation_id=investigation_id,
                stages=stages,
            )

        # Stage 4: Generate structured analysis.
        started = time.perf_counter()

        try:
            analysis = self.llm_service.analyze(
                incident=incident,
                context=context,
            )

            stages.append(
                self._stage(
                    "llm_analysis",
                    "success",
                    started,
                )
            )

        except Exception as exc:
            stages.append(
                self._stage(
                    "llm_analysis",
                    "failed",
                    started,
                    type(exc).__name__,
                )
            )

            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
                investigation_id=investigation_id,
                stages=stages,
            )

        required_fields = {
            "diagnosis",
            "evidence",
            "confidence",
            "possible_causes",
            "recommended_actions",
            "verification_steps",
        }

        if not isinstance(analysis, dict):
            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
                investigation_id=investigation_id,
                stages=stages,
            )

        if not required_fields.issubset(analysis):
            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
                investigation_id=investigation_id,
                stages=stages,
            )

        valid_analysis = (
            isinstance(analysis.get("diagnosis"), str)
            and bool(analysis["diagnosis"].strip())
            and isinstance(analysis.get("evidence"), list)
            and all(
                isinstance(item, str)
                for item in analysis["evidence"]
            )
            and isinstance(analysis.get("confidence"), (int, float))
            and not isinstance(analysis.get("confidence"), bool)
            and 0.0 <= analysis["confidence"] <= 1.0
            and isinstance(analysis.get("possible_causes"), list)
            and all(
                isinstance(item, str)
                for item in analysis["possible_causes"]
            )
            and isinstance(analysis.get("recommended_actions"), list)
            and all(
                isinstance(item, str)
                for item in analysis["recommended_actions"]
            )
            and isinstance(analysis.get("verification_steps"), list)
            and all(
                isinstance(item, str)
                for item in analysis["verification_steps"]
            )
        )

        if not valid_analysis:
            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
                investigation_id=investigation_id,
                stages=stages,
            )

        if analysis["diagnosis"].strip() == (
            "Insufficient evidence to determine the root cause."
        ):
            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
                investigation_id=investigation_id,
                stages=stages,
            )

        # Validate every model-provided citation against retrieved evidence.
        def normalize(value: str) -> str:
            return " ".join(value.casefold().split())

        retrieved_text = [
            normalize(str(item.get("content", "")))
            for item in evidence
        ]

        retrieved_refs = {
            normalize(str(value))
            for item in evidence
            for value in (item.get("source"), item.get("chunk_id"))
            if value
        }

        citations = [
            normalize(item)
            for item in analysis["evidence"]
        ]

        if not citations or any(
            not citation
            or (
                citation not in retrieved_refs
                and not any(
                    len(citation) >= 20 and citation in content
                    for content in retrieved_text
                )
            )
            for citation in citations
        ):
            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
                investigation_id=investigation_id,
                stages=stages,
            )

        # Build a separate response without mutating the LLM result.
        result = dict(analysis)

        result["evidence"] = evidence
        result["tool_diagnostics"] = tool_diagnostics
        result["investigation_id"] = investigation_id
        result["stages"] = stages

        return result