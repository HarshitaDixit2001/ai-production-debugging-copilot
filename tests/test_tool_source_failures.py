import json

import pytest

from app.tools.code_search import CodeSearchTool
from app.tools.documentation_search import DocumentationSearchTool
from app.tools.incident_history import IncidentHistoryTool
from app.tools.log_search import LogSearchTool


@pytest.mark.parametrize(
    "tool_factory",
    [
        lambda path: LogSearchTool(log_dir=str(path)),
        lambda path: DocumentationSearchTool(docs_dir=str(path)),
        lambda path: CodeSearchTool(code_dir=str(path)),
    ],
)
def test_search_tools_raise_when_source_directory_is_missing(
    tmp_path,
    tool_factory,
):
    tool = tool_factory(tmp_path / "missing-source")

    with pytest.raises(FileNotFoundError):
        tool.search("payment HTTP 500")


def test_incident_history_raises_when_source_file_is_missing(tmp_path):
    tool = IncidentHistoryTool(history_file=str(tmp_path / "missing.json"))

    with pytest.raises(FileNotFoundError):
        tool.search("payment timeout")


def test_incident_history_raises_for_malformed_json(tmp_path):
    history_file = tmp_path / "history.json"
    history_file.write_text("{not-json", encoding="utf-8")
    tool = IncidentHistoryTool(history_file=str(history_file))

    with pytest.raises(json.JSONDecodeError):
        tool.search("payment timeout")


def test_incident_history_rejects_wrong_json_shape(tmp_path):
    history_file = tmp_path / "history.json"
    history_file.write_text('{"incident": "not-a-list"}', encoding="utf-8")
    tool = IncidentHistoryTool(history_file=str(history_file))

    with pytest.raises(ValueError, match="JSON list of objects"):
        tool.search("payment timeout")
