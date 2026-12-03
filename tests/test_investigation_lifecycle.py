from unittest.mock import patch

from app.agents.incident_agent import IncidentAgent


INCIDENT = "POST /payment is returning HTTP 500"

VALID_EVIDENCE = [
    {
        "source": "data/logs/error.log",
        "chunk_id": "payment-error-1",
        "content": (
            "POST /payment returned HTTP 500. "
            "Database insertion failed because transaction_id was NULL."
        ),
        "score": 0.95,
    }
]

VALID_ANALYSIS = {
    "diagnosis": "Database insertion failed because transaction_id was NULL.",
    "evidence": ["data/logs/error.log"],
    "confidence": 0.9,
    "possible_causes": ["Missing transaction_id"],
    "recommended_actions": ["Validate transaction_id"],
    "verification_steps": ["Retry POST /payment"],
}


def test_successful_investigation_has_id_and_stage_tracking():
    with (
        patch(
            "app.agents.incident_agent.KnowledgeBase.search",
            return_value=VALID_EVIDENCE,
        ),
        patch(
            "app.agents.incident_agent.EvidenceCollector.collect",
            return_value=[],
        ),
        patch(
            "app.agents.incident_agent.is_relevant_evidence",
            return_value=True,
        ),
        patch(
            "app.agents.incident_agent.LLMService.analyze",
            return_value=VALID_ANALYSIS,
        ),
    ):
        agent = IncidentAgent()
        result = agent.analyze(INCIDENT)

    assert result["investigation_id"]
    assert len(result["investigation_id"]) == 36

    assert [
        stage["stage"] for stage in result["stages"]
    ] == [
        "knowledge_retrieval",
        "tool_collection",
        "context_building",
        "llm_analysis",
    ]

    assert all(
        stage["status"] == "success"
        for stage in result["stages"]
    )


def test_tool_collection_failure_does_not_discard_rag_evidence():
    with (
        patch(
            "app.agents.incident_agent.KnowledgeBase.search",
            return_value=VALID_EVIDENCE,
        ),
        patch(
            "app.agents.incident_agent.EvidenceCollector.collect",
            side_effect=RuntimeError("Private tool failure"),
        ),
        patch(
            "app.agents.incident_agent.is_relevant_evidence",
            return_value=True,
        ),
        patch(
            "app.agents.incident_agent.LLMService.analyze",
            return_value=VALID_ANALYSIS,
        ),
    ):
        agent = IncidentAgent()
        result = agent.analyze(INCIDENT)

    assert result["diagnosis"] == VALID_ANALYSIS["diagnosis"]
    assert len(result["evidence"]) == len(VALID_EVIDENCE)

    for actual, expected in zip(
        result["evidence"],
        VALID_EVIDENCE,
    ):
        assert actual["source"] == expected["source"]
        assert actual["chunk_id"] == expected["chunk_id"]
        assert actual["content"] == expected["content"]
        assert actual["score"] == expected["score"]
        assert actual["tool"] == "knowledge_base"

    failed_stage = next(
        stage
        for stage in result["stages"]
        if stage["stage"] == "tool_collection"
    )

    assert failed_stage["status"] == "failed"
    assert failed_stage["error_type"] == "RuntimeError"


def test_knowledge_retrieval_failure_does_not_prevent_tool_collection():
    with (
        patch(
            "app.agents.incident_agent.KnowledgeBase.search",
            side_effect=RuntimeError("Private retrieval failure"),
        ),
        patch(
            "app.agents.incident_agent.EvidenceCollector.collect",
            return_value=[
                {
                    "source": "data/logs/error.log",
                    "chunk_id": "payment-error-1",
                    "content": (
                        "POST /payment returned HTTP 500. "
                        "Database insertion failed because transaction_id was NULL."
                    ),
                    "score": 0.95,
                }
            ],
        ),
        patch(
            "app.agents.incident_agent.LLMService.analyze",
            return_value=VALID_ANALYSIS,
        ),
    ):
        agent = IncidentAgent()
        result = agent.analyze(INCIDENT)

    assert result["diagnosis"] == VALID_ANALYSIS["diagnosis"]

    failed_stage = next(
        stage
        for stage in result["stages"]
        if stage["stage"] == "knowledge_retrieval"
    )

    assert failed_stage["status"] == "failed"


def test_llm_failure_returns_safe_abstention():
    with (
        patch(
            "app.agents.incident_agent.KnowledgeBase.search",
            return_value=VALID_EVIDENCE,
        ),
        patch(
            "app.agents.incident_agent.EvidenceCollector.collect",
            return_value=[],
        ),
        patch(
            "app.agents.incident_agent.is_relevant_evidence",
            return_value=True,
        ),
        patch(
            "app.agents.incident_agent.LLMService.analyze",
            side_effect=RuntimeError("Sensitive provider details"),
        ),
    ):
        agent = IncidentAgent()
        result = agent.analyze(INCIDENT)

    assert result["diagnosis"] == (
        "Insufficient evidence to determine the root cause."
    )
    assert result["confidence"] == 0.0
    assert result["evidence"] == []

    llm_stage = result["stages"][-1]

    assert llm_stage["stage"] == "llm_analysis"
    assert llm_stage["status"] == "failed"
    assert llm_stage["error_type"] == "RuntimeError"

    assert "Sensitive provider details" not in str(result)

from app.models.incident import InvestigationStage


def test_investigation_stage_accepts_timed_out_status():
    stage = InvestigationStage(
        stage="tool_collection",
        status="timed_out",
        duration_ms=30000.0,
        error_type=None,
    )

    assert stage.status == "timed_out"

