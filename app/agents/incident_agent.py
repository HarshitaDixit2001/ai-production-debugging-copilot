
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

    def _insufficient_evidence(
        self,
        tool_diagnostics: list[dict] | None = None,
    ) -> dict:
        return {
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
        # Retrieve relevant knowledge-base evidence.
        rag_results = self.knowledge_base.search(
            incident,
            top_k=5,
        )

        evidence = [
            {
                "source": item["source"],
                "chunk_id": item.get("chunk_id", "rag"),
                "content": item["content"],
                "score": item.get("score", 0.0),
            }
            for item in rag_results
            if isinstance(item, dict)
            and isinstance(item.get("content"), (str, dict))
            and bool(item.get("content"))
        ]

        evidence = [
            item
            for item in evidence
            if is_relevant_evidence(
                incident,
                item,
                minimum_score=0.35,
            )
        ]

        # Collect additional evidence from diagnostic tools.
        tool_results = self.evidence_collector.collect(
            incident,
            top_k=5,
        )

        tool_diagnostics = getattr(
            self.evidence_collector,
            "last_tool_runs",
            [],
        )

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
                )

            evidence = [
                item
                for item in evidence
                if extract_endpoint(evidence_text(item))
                in (None, query_endpoint)
            ]

        # Abstain when no relevant evidence is available.
        if not evidence:
            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
            )

        # Build model context only from validated evidence.
        context = self.context_builder.build(evidence)

        analysis = self.llm_service.analyze(
            incident=incident,
            context=context,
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
            )

        if not required_fields.issubset(analysis):
            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
            )

        # Validate the structure and types of the model response.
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
            )

        # A model's abstention must remain an abstention.
        if analysis["diagnosis"].strip() == (
            "Insufficient evidence to determine the root cause."
        ):
            return self._insufficient_evidence(
                tool_diagnostics=tool_diagnostics,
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
            )

        # Return validated retrieved evidence, not model-invented records.
        analysis["evidence"] = evidence
        analysis["tool_diagnostics"] = tool_diagnostics

        return analysis
