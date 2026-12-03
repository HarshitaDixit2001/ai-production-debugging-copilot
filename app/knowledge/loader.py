import hashlib
from pathlib import Path


class DocumentLoader:
    SUPPORTED_TEXT_EXTENSIONS = {".log", ".md", ".py"}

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

    def _load_file(self, path: Path) -> dict:
        content = path.read_text(encoding="utf-8")
        source = str(path)

        return {
            "source": source,
            "document_id": hashlib.sha256(
                source.encode("utf-8")
            ).hexdigest(),
            "file_type": path.suffix.lower().lstrip("."),
            "content_hash": hashlib.sha256(
                content.encode("utf-8")
            ).hexdigest(),
            "content": content,
        }

    def load_text_files(self) -> list[dict]:
        self._ensure_data_directory()

        documents = []

        for path in sorted(self.data_dir.rglob("*")):
            if (
                path.is_file()
                and path.suffix.lower() in self.SUPPORTED_TEXT_EXTENSIONS
            ):
                documents.append(self._load_file(path))

        return documents

    def load_json_files(self) -> list[dict]:
        self._ensure_data_directory()

        documents = []

        for path in sorted(self.data_dir.rglob("*.json")):
            if path.is_file():
                documents.append(self._load_file(path))

        return documents

    def load_all(self) -> list[dict]:
        return self.load_text_files() + self.load_json_files()