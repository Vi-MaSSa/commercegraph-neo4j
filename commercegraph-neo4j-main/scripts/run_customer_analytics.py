"""Run existing customer analytics queries and export their results."""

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
PURCHASE_BEHAVIOR_QUERY = Path(
    "03_customer_behavior/01_customer_purchase_behavior.cypher"
)
CUSTOMER_SEGMENTATION_QUERY = Path(
    "03_customer_behavior/"
    "02_customer_segmentation.cypher02_customer_segmentation.cypher"
)


def main(overwrite: bool = False) -> int:
    """Execute the existing behavior and segmentation queries and export CSVs."""
    try:
        config = Neo4jConfig.from_env()
        with Neo4jClient(config) as client:
            client.verify_connectivity()
            analytics = AnalyticsService(client)
            exporter = AnalyticsExportService()

            purchase_behavior = analytics.execute(PURCHASE_BEHAVIOR_QUERY)
            customer_segmentation = analytics.execute(
                CUSTOMER_SEGMENTATION_QUERY
            )
            outputs = (
                (
                    purchase_behavior,
                    "customer_purchase_behavior.csv",
                ),
                (
                    customer_segmentation,
                    "customer_segmentation.csv",
                ),
            )
            for dataframe, filename in outputs:
                output_path = exporter.export(
                    dataframe,
                    filename,
                    overwrite=overwrite,
                )
                print(
                    f"CSV output: {output_path} "
                    f"(dimensions: {dataframe.shape})"
                )
        return 0
    except ConfigurationError as error:
        logger.error("%s", error)
        return 1
    except FileExistsError:
        logger.error(
            "Customer analytics CSV already exists; pass --overwrite to replace it."
        )
        return 1
    except (Neo4jError, OSError, RuntimeError, TypeError, ValueError) as error:
        logger.error(
            "Customer analytics extraction failed (%s).",
            type(error).__name__,
        )
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing customer analytics CSVs in data/analytics/.",
    )
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main(overwrite=arguments.overwrite))
