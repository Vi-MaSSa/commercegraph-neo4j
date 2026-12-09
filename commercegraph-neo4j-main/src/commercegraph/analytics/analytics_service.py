"""Execute existing Cypher queries and return Pandas DataFrames."""

import logging
from pathlib import Path
from time import perf_counter
from typing import Any, Mapping

import pandas as pd
from neo4j.exceptions import Neo4jError

from commercegraph.analytics.query_loader import CypherQueryLoader
from commercegraph.database.neo4j_client import Neo4jClient

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Coordinate Cypher loading, read execution, and DataFrame conversion."""

    def __init__(
        self,
        client: Neo4jClient,
        query_loader: CypherQueryLoader | None = None,
    ) -> None:
        """Create an analytics service using an existing Neo4j client."""
        self._client = client
        self._query_loader = query_loader or CypherQueryLoader()

    def execute(
        self,
        relative_path: str | Path,
        parameters: Mapping[str, Any] | None = None,
    ) -> pd.DataFrame:
        """Load and execute a Cypher query as a DataFrame.

        Args:
            relative_path: Path relative to ``cypher/queries``.
            parameters: Optional Cypher parameters.

        Raises:
            Neo4jError: If the database cannot execute the read query.
            OSError: If the query file cannot be read.
            RuntimeError: If the Neo4j client is closed.
            TypeError: If query results cannot be converted to a DataFrame.
            ValueError: If the query path is invalid or conversion fails.
        """
        query_name = Path(relative_path).as_posix()
        started_at = perf_counter()
        try:
            query = self._query_loader.load(relative_path)
            records = self._client.execute_read(query, parameters)
            dataframe = pd.DataFrame.from_records(records)
        except (Neo4jError, OSError, RuntimeError, TypeError, ValueError) as error:
            duration = perf_counter() - started_at
            logger.error(
                "Analytics query '%s' failed after %.3f seconds (%s).",
                query_name,
                duration,
                type(error).__name__,
            )
            raise

        duration = perf_counter() - started_at
        logger.info(
            "Analytics query '%s' completed in %.3f seconds.",
            query_name,
            duration,
        )
        return dataframe
