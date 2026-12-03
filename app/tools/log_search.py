
from pathlib import Path

from app.tools.base import BaseIncidentTool, check_deadline
from app.tools.search_utils import extract_query_terms


class LogSearchTool(BaseIncidentTool):
    name = "log_search"

    def __init__(self, log_dir: str = "data/logs"):
        project_root = Path(__file__).resolve().parents[2]
        configured_path = Path(log_dir)

        self.log_dir = (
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
        query_terms = extract_query_terms(query)

        if not query_terms or top_k <= 0:
            return []

        if not self.log_dir.exists():
            raise FileNotFoundError(
                f"LogSearch source directory is missing: {self.log_dir}"
            )
        if not self.log_dir.is_dir():
            raise NotADirectoryError(
                f"LogSearch source path is not a directory: {self.log_dir}"
            )

        results = []

        for path in self.log_dir.glob("*.log"):
            check_deadline(deadline, results)

            with path.open("r", encoding="utf-8") as file:
                for line_number, line in enumerate(file, start=1):
                    check_deadline(deadline, results)

                    line_lower = line.lower()
                    matched_terms = [
                        term for term in query_terms if term in line_lower
                    ]

                    if matched_terms:
                        results.append(
                            {
                                "tool": self.name,
                                "source": str(path),
                                "line": line_number,
                                "content": line.rstrip("\r\n"),
                                "score": len(matched_terms) / len(query_terms),
                            }
                        )

        results.sort(key=lambda item: item["score"], reverse=True)
        return results[:top_k]
