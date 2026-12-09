"""Run the product performance query and export its DataFrame."""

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
PRODUCT_PERFORMANCE_QUERY = Path(
    "06_product_analytics/01_product_performance.cypher"
)
PRODUCT_PERFORMANCE_CSV = "product_performance.csv"


def main(overwrite: bool = False) -> int:
    """Execute the existing read-only product query and export its results."""
    try:
        config = Neo4jConfig.from_env()
        with Neo4jClient(config) as client:
            client.verify_connectivity()
            dataframe = AnalyticsService(client).execute(
                PRODUCT_PERFORMANCE_QUERY
            )
            if dataframe.empty:
                raise ValueError(
                    "Product performance query returned no product rows."
                )
            output_path = AnalyticsExportService().export(
                dataframe,
                PRODUCT_PERFORMANCE_CSV,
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
            "Product analytics CSV already exists; pass --overwrite to replace it."
        )
        return 1
    except (Neo4jError, OSError, RuntimeError, TypeError, ValueError) as error:
        logger.error(
            "Product analytics extraction failed (%s).",
            type(error).__name__,
        )
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace product_performance.csv in data/analytics/.",
    )
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main(overwrite=arguments.overwrite))
