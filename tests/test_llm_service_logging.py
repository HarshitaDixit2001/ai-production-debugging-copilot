from unittest.mock import patch

import pytest

from app.services.llm_service import LLMService


def test_llm_failure_does_not_log_incident_or_provider_error(caplog):
    sensitive_incident = "PRIVATE_CUSTOMER_TOKEN_98765 POST /payment failed"

    with patch(
        "app.services.llm_service.Client"
    ) as client_class:
        client_class.return_value.chat.side_effect = RuntimeError(
            "PRIVATE_TRANSPORT_PAYLOAD_12345"
        )

        with caplog.at_level("ERROR"):
            with pytest.raises(RuntimeError, match="Local LLM analysis failed"):
                LLMService().analyze(
                    incident=sensitive_incident,
                    context="Payment endpoint returned HTTP 500.",
                )

    assert sensitive_incident not in caplog.text
    assert "PRIVATE_TRANSPORT_PAYLOAD_12345" not in caplog.text
    assert "RuntimeError" in caplog.text
