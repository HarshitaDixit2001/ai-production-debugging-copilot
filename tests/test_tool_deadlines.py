
import time
from unittest.mock import patch

import pytest

from app.tools.base import ToolDeadlineExceeded, check_deadline
from app.tools.evidence_collector import EvidenceCollector


def test_check_deadline_does_nothing_without_deadline():
    check_deadline(None)


def test_check_deadline_raises_after_deadline():
    with pytest.raises(ToolDeadlineExceeded):
        check_deadline(time.monotonic() - 1)


def test_expired_deadline_marks_remaining_tools_as_timed_out():
    collector = EvidenceCollector()

    result = collector.collect_with_diagnostics(
        "payment transaction_id",
        top_k=2,
        deadline=time.monotonic() - 1,
    )

    assert result["evidence"] == []
    assert len(result["tool_runs"]) == 4
    assert all(
        run["status"] == "timed_out"
        for run in result["tool_runs"]
    )


def test_collector_preserves_partial_evidence_on_tool_timeout():
    collector = EvidenceCollector()

    partial_evidence = {
        "tool": "log_search",
        "source": "logs/payment.log",
        "content": "Payment transaction_id failed with HTTP 500.",
        "score": 0.9,
    }

    with (
        patch.object(
            collector.tools[0],
            "search",
            side_effect=ToolDeadlineExceeded([partial_evidence]),
        ),
        patch.object(
            collector.tools[1],
            "search",
            return_value=[],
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
            "payment transaction_id HTTP 500",
            top_k=2,
        )

    assert result["tool_runs"][0]["status"] == "timed_out"
    assert result["tool_runs"][0]["error_type"] == "ToolDeadlineExceeded"
    assert result["evidence"]
    assert result["evidence"][0]["source"] == "logs/payment.log"

from app.tools.log_search import LogSearchTool


def test_log_search_preserves_matches_found_before_deadline(
    tmp_path,
    monkeypatch,
):
    log_file = tmp_path / "payment.log"
    log_file.write_text(
        "Payment transaction_id failed with HTTP 500.\n"
        "Payment transaction_id retry failed.\n",
        encoding="utf-8",
    )

    tool = LogSearchTool(log_dir=str(tmp_path))
    calls = 0

    def expire_during_scan(deadline, partial_results=None):
        nonlocal calls
        calls += 1

        if calls == 3:
            raise ToolDeadlineExceeded(partial_results)

    monkeypatch.setattr(
        "app.tools.log_search.check_deadline",
        expire_during_scan,
    )

    with pytest.raises(ToolDeadlineExceeded) as exc_info:
        tool.search(
            "payment transaction_id",
            deadline=100.0,
        )

    partial_results = exc_info.value.partial_results

    assert len(partial_results) == 1
    assert partial_results[0]["tool"] == "log_search"
    assert "HTTP 500" in partial_results[0]["content"]