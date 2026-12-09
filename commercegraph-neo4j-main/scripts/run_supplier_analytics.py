"""Run existing supplier analytics queries and export their results."""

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
SUPPLIER_QUERIES = (
    (
        Path("04_supplier_analysis/01_supplier_product_coverage.cypher"),
        "supplier_product_coverage.csv",
    ),
    (
        Path("04_supplier_analysis/02_product_supplier_dependency.cypher"),
        "product_supplier_dependency.csv",
    ),
    (
        Path("04_supplier_analysis/03_supplier_concentration.cypher"),
        "supplier_concentration.csv",
    ),
    (
        Path("04_supplier_analysis/04_supplier_hhi.cypher"),
        "supplier_hhi.csv",
    ),
)


def main(overwrite: bool = False) -> int:
    """Run each existing supplier query and export its DataFrame."""
    try:
        config = Neo4jConfig.from_env()
        with Neo4jClient(config) as client:
            client.verify_connectivity()
            analytics = AnalyticsService(client)
            exporter = AnalyticsExportService()

            for query_path, filename in SUPPLIER_QUERIES:
                dataframe = analytics.execute(query_path)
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
            "Supplier analytics CSV already exists; pass --overwrite to replace it."
        )
        return 1
    except (Neo4jError, OSError, RuntimeError, TypeError, ValueError) as error:
        logger.error(
            "Supplier analytics extraction failed (%s).",
            type(error).__name__,
        )
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing supplier analytics CSVs in data/analytics/.",
    )
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main(overwrite=arguments.overwrite))
