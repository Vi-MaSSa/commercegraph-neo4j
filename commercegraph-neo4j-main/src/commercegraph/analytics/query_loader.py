"""Load Cypher queries from the project's query directory."""

from pathlib import Path


class CypherQueryLoader:
    """Load existing ``.cypher`` files by path relative to the query directory."""

    def __init__(self, query_root: Path | None = None) -> None:
        """Create a loader for the project's ``cypher/queries`` directory.

        Args:
            query_root: Optional alternate query directory, useful for isolated
                environments and tests.
        """
        default_root = Path(__file__).resolve().parents[3] / "cypher" / "queries"
        self._query_root = (query_root or default_root).resolve()

    def load(self, relative_path: str | Path) -> str:
        """Read a Cypher file addressed by a path relative to the query root.

        Raises:
            ValueError: If the path is absolute, escapes the query root, or
                does not identify a ``.cypher`` file.
            FileNotFoundError: If the requested query file does not exist.
            OSError: If the query file cannot be read.
        """
        path = Path(relative_path)
        if path.is_absolute():
            raise ValueError("Query path must be relative to the query directory.")
        if path.suffix.lower() != ".cypher":
            raise ValueError("Query file must have a .cypher extension.")

        resolved_path = (self._query_root / path).resolve()
        try:
            resolved_path.relative_to(self._query_root)
        except ValueError as error:
            raise ValueError("Query path must remain inside the query directory.") from error

        if not resolved_path.is_file():
            raise FileNotFoundError(
                f"Cypher query not found: {path.as_posix()}"
            )
        return resolved_path.read_text(encoding="utf-8")
