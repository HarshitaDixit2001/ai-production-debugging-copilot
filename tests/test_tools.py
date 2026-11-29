
from unittest.mock import patch

from app.tools.evidence_collector import EvidenceCollector

def test_evidence_collector_reports_tool_execution_status():
    collector = EvidenceCollector()

    valid_evidence = {
        "source": "docs/api_documentation.md",
        "chunk_id": "payment-1",
        "content": "Payment requires transaction_id.",
        "score": 0.9,
    }

    with (
        patch.object(
            collector.tools[0],
            "search",
            side_effect=RuntimeError("Log source unavailable"),
        ),
        patch.object(
            collector.tools[1],
            "search",
            return_value=[valid_evidence],
        ),
        patch.object(
            collector.tools[2],
            "search",
            return_value=[],
        ),
        patch.object(
            collector.tools[3],
            "search",
            return_value=[],
        ),
    ):
        result = collector.collect_with_diagnostics(
            "payment transaction_id",
            top_k=2,
        )

    assert len(result["tool_runs"]) == 4

    log_run = result["tool_runs"][0]

    assert log_run["status"] == "failed"
    assert log_run["error_type"] == "RuntimeError"

    documentation_run = result["tool_runs"][1]

    assert documentation_run["status"] == "success"
    assert documentation_run["result_count"] == 1
    assert documentation_run["accepted_count"] == 1

    assert all(
        run["duration_ms"] >= 0
        for run in result["tool_runs"]
    )

    assert result["evidence"]
    assert result["evidence"][0]["source"] == (
        "docs/api_documentation.md"
    )


def test_successful_empty_search_is_not_a_tool_failure():
    collector = EvidenceCollector()

    with (
        patch.object(collector.tools[0], "search", return_value=[]),
        patch.object(collector.tools[1], "search", return_value=[]),
        patch.object(collector.tools[2], "search", return_value=[]),
        patch.object(collector.tools[3], "search", return_value=[]),
    ):
        result = collector.collect_with_diagnostics(
            "payment transaction_id",
            top_k=2,
        )

    assert len(result["tool_runs"]) == 4

    assert all(
        run["status"] == "success"
        for run in result["tool_runs"]
    )

    assert all(
        run["result_count"] == 0
        and run["accepted_count"] == 0
        for run in result["tool_runs"]
    )

    assert result["evidence"] == []


def test_collect_preserves_backward_compatible_list_response():
    collector = EvidenceCollector()

    with (
        patch.object(
            collector.tools[0],
            "search",
            return_value=[
                {
                    "source": "logs/payment.log",
                    "chunk_id": "payment-1",
                    "content": "Payment transaction_id failure.",
                    "score": 0.9,
                }
            ],
        ),
        patch.object(collector.tools[1], "search", return_value=[]),
        patch.object(collector.tools[2], "search", return_value=[]),
        patch.object(collector.tools[3], "search", return_value=[]),
    ):
        result = collector.collect(
            "payment transaction_id",
            top_k=2,
        )

    assert isinstance(result, list)
    assert result
