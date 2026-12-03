
import json
from pathlib import Path

from app.tools.base import BaseIncidentTool, check_deadline
from app.tools.search_utils import extract_query_terms


class IncidentHistoryTool(BaseIncidentTool):
    name = "incident_history"

    def __init__(self, history_file: str = "data/incidents/incident_history.json"):
        project_root = Path(__file__).resolve().parents[2]
        configured_path = Path(history_file)

        self.history_file = (
            configured_path
            if configured_path.is_absolute()
            else project_root / configured_path
        )

    def search(
        self,
        query: str,
        top_k: int = 5,
        deadline: float | None = None,
    ) -> list[dict]:
        if top_k <= 0:
            return []

        if not self.history_file.exists():
            raise FileNotFoundError(
                f"Incident history source is missing: {self.history_file}"
            )
        if not self.history_file.is_file():
            raise IsADirectoryError(
                f"Incident history source is not a file: {self.history_file}"
            )

        check_deadline(deadline)

        incidents = json.loads(
            self.history_file.read_text(encoding="utf-8")
        )

        check_deadline(deadline)

        if not isinstance(incidents, list) or any(
            not isinstance(incident, dict) for incident in incidents
        ):
            raise ValueError("Incident history must contain a JSON list of objects.")

        query_terms = extract_query_terms(query)

        if not query_terms:
            return []

        results = []

        for incident in incidents:
            check_deadline(deadline, results)

            searchable = " ".join(
                [
                    incident.get("title", ""),
                    incident.get("description", ""),
                    incident.get("root_cause", ""),
                    incident.get("service", ""),
                    incident.get("resolution", ""),
                    " ".join(incident.get("evidence", [])),
                ]
            ).lower()

            matched_terms = {
                term for term in query_terms if term in searchable
            }

            if matched_terms:
                results.append(
                    {
                        "tool": self.name,
                        "source": str(self.history_file),
                        "incident_id": incident.get("incident_id", "unknown"),
                        "content": incident,
                        "score": len(matched_terms) / len(query_terms),
                    }
                )

        results.sort(
            key=lambda result: result["score"],
            reverse=True,
        )

        return results[:top_k]
