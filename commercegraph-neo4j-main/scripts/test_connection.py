"""Verify Neo4j Aura connectivity and run a read-only node count."""

import logging
import sys
from pathlib import Path

from neo4j.exceptions import Neo4jError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.config import ConfigurationError, Neo4jConfig  # noqa: E402
from commercegraph.database.neo4j_client import Neo4jClient  # noqa: E402

logger = logging.getLogger(__name__)


def main() -> int:
    """Check connectivity, report the node count, and always close the driver."""
    try:
        config = Neo4jConfig.from_env()
        with Neo4jClient(config) as client:
            client.verify_connectivity()
            rows = client.execute_read(
                "MATCH (n) RETURN count(n) AS total_nodes"
            )
            print(f"Total nodes: {rows[0]['total_nodes']}")
        return 0
    except ConfigurationError as error:
        logger.error("%s", error)
        return 1
    except (Neo4jError, RuntimeError, ValueError) as error:
        logger.error(
            "Neo4j connection test failed (%s).",
            type(error).__name__,
        )
        return 1


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main())
