
from abc import ABC, abstractmethod


class ToolDeadlineExceeded(TimeoutError):
    """Raised when a diagnostic tool reaches its investigation deadline."""

    def __init__(self, partial_results: list[dict] | None = None):
        super().__init__("Diagnostic tool exceeded the investigation deadline.")
        self.partial_results = partial_results or []


def check_deadline(
    deadline: float | None,
    partial_results: list[dict] | None = None,
) -> None:
    """Raise when the optional monotonic deadline has expired."""
    if deadline is None:
        return

    import time

    if time.monotonic() >= deadline:
        raise ToolDeadlineExceeded(partial_results)


class BaseIncidentTool(ABC):
    name: str

    @abstractmethod
    def search(
        self,
        query: str,
        top_k: int = 5,
        deadline: float | None = None,
    ) -> list[dict]:
        raise NotImplementedError
