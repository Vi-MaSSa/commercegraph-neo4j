"""Run existing Cypher inventory queries and export their DataFrames."""

import argparse
import logging
import sys
from pathlib import Path

from neo4j.exceptions import Neo4jError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.analytics.analytics_service import AnalyticsService  # noqa: E402
from commercegraph.analytics.export_service import AnalyticsExportService  # noqa: E402
from commercegraph.config import ConfigurationError, Neo4jConfig  # noqa: E402
from commercegraph.database.neo4j_client import Neo4jClient  # noqa: E402

logger = logging.getLogger(__name__)
NODE_INVENTORY_QUERY = Path(
    "01_database_discovery/01_node_inventory.cypher"
)
RELATIONSHIP_INVENTORY_QUERY = Path(
    "01_database_discovery/02_relationship_inventory.cypher"
)
TOTAL_NODE_COUNT_QUERY = Path(
    "01_database_discovery/09_total_node_count.cypher"
)


def main(overwrite: bool = False) -> int:
    """Run inventory queries, export their results, and display node inventory."""
    try:
        config = Neo4jConfig.from_env()
        with Neo4jClient(config) as client:
            client.verify_connectivity()
            analytics = AnalyticsService(client)
            exporter = AnalyticsExportService()

            node_inventory = analytics.execute(NODE_INVENTORY_QUERY)
            relationship_inventory = analytics.execute(
                RELATIONSHIP_INVENTORY_QUERY
            )
            total_node_count = analytics.execute(TOTAL_NODE_COUNT_QUERY)

            output_paths = (
                exporter.export(
                    node_inventory,
                    "database_inventory.csv",
                    overwrite=overwrite,
                ),
                exporter.export(
                    relationship_inventory,
                    "relationship_inventory.csv",
                    overwrite=overwrite,
                ),
                exporter.export(
                    total_node_count,
                    "database_total_nodes.csv",
                    overwrite=overwrite,
                ),
            )
            print(node_inventory.head(5))
            for output_path in output_paths:
                print(f"CSV output: {output_path}")
            print(f"DataFrame dimensions: {node_inventory.shape}")
        return 0
    except ConfigurationError as error:
        logger.error("%s", error)
        return 1
    except FileExistsError:
        logger.error(
            "Analytics CSV already exists; pass --overwrite to replace it."
        )
        return 1
    except (Neo4jError, OSError, RuntimeError, TypeError, ValueError) as error:
        logger.error(
            "Analytics run failed (%s).",
            type(error).__name__,
        )
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing analytics CSVs in data/analytics/.",
    )
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main(overwrite=arguments.overwrite))
