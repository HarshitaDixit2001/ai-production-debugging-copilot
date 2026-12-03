from pathlib import Path


class DocumentLoader:
    def __init__(self, data_dir: str = "data"):
        configured_path = Path(data_dir)
        project_root = Path(__file__).resolve().parents[2]
        self.data_dir = (
            configured_path
            if configured_path.is_absolute()
            else project_root / configured_path
        )

    def _ensure_data_directory(self) -> None:
        if not self.data_dir.exists():
            raise FileNotFoundError(
                f"Knowledge data directory does not exist: {self.data_dir}"
            )
        if not self.data_dir.is_dir():
            raise NotADirectoryError(
                f"Knowledge data path is not a directory: {self.data_dir}"
            )

    def load_text_files(self) -> list[dict]:
        self._ensure_data_directory()
        documents = []

        for path in self.data_dir.rglob("*"):
            if path.is_file() and path.suffix.lower() in {".log", ".md", ".py"}:
                documents.append(
                    {
                        "source": str(path),
                        "content": path.read_text(encoding="utf-8"),
                    }
                )

        return documents

    def load_json_files(self) -> list[dict]:
        self._ensure_data_directory()
        documents = []

        for path in self.data_dir.rglob("*.json"):
            documents.append(
                {
                    "source": str(path),
                    "content": path.read_text(encoding="utf-8"),
                }
            )

        return documents

    def load_all(self) -> list[dict]:
        return self.load_text_files() + self.load_json_files()
