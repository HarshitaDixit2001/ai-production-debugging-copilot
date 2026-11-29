from app.tools.evidence_collector import EvidenceCollector


def test_payment_500_retrieves_relevant_evidence():
    collector = EvidenceCollector()

    results = collector.collect(
        "POST /payment is returning HTTP 500",
        top_k=5,
    )

    assert results, "Expected evidence for the payment HTTP 500 incident."

    searchable_content = " ".join(
        str(item.get("content", ""))
        for item in results
    ).lower()

    assert (
        "payment" in searchable_content
        or "transaction_id" in searchable_content
        or "500" in searchable_content
    ), "Retrieved evidence did not contain expected incident terms."

def test_payment_timeout_retrieves_matching_incident_history():
    collector = EvidenceCollector()

    results = collector.collect(
        "Payment API requests are timing out",
        top_k=5,
    )

    history_results = [
        item for item in results
        if item.get("tool") == "incident_history"
    ]

    assert history_results, "Expected matching payment timeout history."

    assert any(
        item.get("incident_id") == "INC-002"
        for item in history_results
    )


def test_unknown_endpoint_does_not_retrieve_unrelated_history():
    collector = EvidenceCollector()

    results = collector.collect(
        "POST /unknown returns HTTP 500 with no matching logs or documentation",
        top_k=5,
    )

    assert results == []