"""Generate a read-only SHA-256 fingerprint of delivered order-product pairs."""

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
from commercegraph.integrity.neo4j_fingerprint import (  # noqa: E402
    fingerprint_delivered_order_product_pairs,
)

logger = logging.getLogger(__name__)


def main() -> int:
    """Connect to Neo4j read-only and print the delivered-pair fingerprint."""
    try:
        with Neo4jClient(Neo4jConfig.from_env()) as client:
            client.verify_connectivity()
            fingerprint = fingerprint_delivered_order_product_pairs(client)
        print(f"SHA-256: {fingerprint}")
        return 0
    except ConfigurationError as error:
        logger.error("%s", error)
        return 1
    except Neo4jError as error:
        logger.error(
            "Fingerprint query failed (%s).",
            type(error).__name__,
        )
        return 1
    except (KeyError, RuntimeError, TypeError, ValueError) as error:
        logger.error("Fingerprint generation failed: %s", error)
        return 1


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main())
