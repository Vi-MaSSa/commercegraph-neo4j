"""Environment-backed configuration for the Neo4j connection."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


class ConfigurationError(ValueError):
    """Raised when required Neo4j configuration is missing."""


@dataclass(frozen=True, repr=False)
class Neo4jConfig:
    """Connection settings loaded from environment variables or a .env file."""

    uri: str
    username: str
    password: str
    database: str

    @classmethod
    def from_env(cls, env_file: Path | None = None) -> "Neo4jConfig":
        """Load and validate all required Neo4j settings.

        Args:
            env_file: Optional path to the dotenv file. Defaults to the project
                root's ``.env`` file.

        Raises:
            ConfigurationError: If one or more required settings are unset or
                blank.
        """
        dotenv_path = env_file or Path(__file__).resolve().parents[2] / ".env"
        load_dotenv(dotenv_path=dotenv_path)

        names = (
            "NEO4J_URI",
            "NEO4J_USERNAME",
            "NEO4J_PASSWORD",
            "NEO4J_DATABASE",
        )
        values = {name: os.getenv(name) for name in names}
        missing = [
            name for name, value in values.items()
            if value is None or not value.strip()
        ]
        if missing:
            raise ConfigurationError(
                "Missing required Neo4j settings: " + ", ".join(missing)
            )

        return cls(
            uri=values["NEO4J_URI"] or "",
            username=values["NEO4J_USERNAME"] or "",
            password=values["NEO4J_PASSWORD"] or "",
            database=values["NEO4J_DATABASE"] or "",
        )
