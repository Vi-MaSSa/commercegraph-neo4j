"""Reusable, read-only Neo4j client."""

import logging
from typing import Any, Mapping

from neo4j import Driver, GraphDatabase, ManagedTransaction
from neo4j.exceptions import Neo4jError

from commercegraph.config import Neo4jConfig

logger = logging.getLogger(__name__)


class Neo4jClient:
    """Manage a Neo4j driver and run read-only queries against one database."""

    def __init__(self, config: Neo4jConfig) -> None:
        """Create a driver using the supplied connection settings."""
        self._driver: Driver = GraphDatabase.driver(
            config.uri,
            auth=(config.username, config.password),
        )
        self._database = config.database
        self._closed = False

    def __enter__(self) -> "Neo4jClient":
        """Return this client for use as a context manager."""
        self._ensure_open()
        return self

    def __exit__(
        self,
        _exc_type: object,
        _exc_value: object,
        _traceback: object,
    ) -> None:
        """Close the driver when leaving a context manager."""
        self.close()

    def verify_connectivity(self) -> None:
        """Verify that the driver can connect to Neo4j.

        Raises:
            Neo4jError: If connectivity verification fails.
            RuntimeError: If the client has already been closed.
        """
        self._ensure_open()
        try:
            self._driver.verify_connectivity()
        except Neo4jError as error:
            logger.error(
                "Neo4j connectivity verification failed (%s).",
                type(error).__name__,
            )
            raise

    def execute_read(
        self,
        query: str,
        parameters: Mapping[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """Execute a query in a managed read transaction and return its rows.

        Args:
            query: A read-only Cypher query.
            parameters: Optional query parameters.

        Raises:
            Neo4jError: If query execution fails.
            RuntimeError: If the client has already been closed.
        """
        self._ensure_open()
        try:
            with self._driver.session(database=self._database) as session:
                return session.execute_read(
                    self._run_read,
                    query,
                    dict(parameters or {}),
                )
        except Neo4jError as error:
            logger.error(
                "Neo4j read query failed (%s).",
                type(error).__name__,
            )
            raise

    @staticmethod
    def _run_read(
        transaction: ManagedTransaction,
        query: str,
        parameters: Mapping[str, Any],
    ) -> list[dict[str, Any]]:
        """Run a query callback within the driver's managed read transaction."""
        return transaction.run(query, parameters).data()

    def close(self) -> None:
        """Close the driver; calling this method more than once is safe."""
        if self._closed:
            return
        self._closed = True
        try:
            self._driver.close()
        except Neo4jError as error:
            logger.error(
                "Failed to close Neo4j driver (%s).",
                type(error).__name__,
            )
            raise

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("Neo4j client is closed.")
