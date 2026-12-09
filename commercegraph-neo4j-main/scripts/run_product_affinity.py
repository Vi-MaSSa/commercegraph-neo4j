"""Run Product Affinity queries and export their read-only results."""

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd
from neo4j.exceptions import Neo4jError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.analytics.analytics_service import AnalyticsService  # noqa: E402
from commercegraph.analytics.export_service import AnalyticsExportService  # noqa: E402
from commercegraph.analytics.product_affinity_schema import (  # noqa: E402
    PRODUCT_AFFINITY_COLUMNS,
    PRODUCT_AFFINITY_METRICS_CSV,
    PRODUCT_AFFINITY_METRICS_QUERY,
    PRODUCT_AFFINITY_SUMMARY_COLUMNS,
    PRODUCT_AFFINITY_SUMMARY_CSV,
    PRODUCT_AFFINITY_SUMMARY_QUERY,
)
from commercegraph.config import ConfigurationError, Neo4jConfig  # noqa: E402
from commercegraph.database.neo4j_client import Neo4jClient  # noqa: E402
from commercegraph.integrity.neo4j_fingerprint import (  # noqa: E402
    read_delivered_order_product_fingerprint,
)
from commercegraph.integrity.product_affinity_metadata import (  # noqa: E402
    PRODUCT_AFFINITY_METADATA_FILENAME,
    create_product_affinity_metadata,
    write_product_affinity_metadata,
)

logger = logging.getLogger(__name__)


def main(overwrite: bool = False) -> int:
    """Execute Product Affinity reads and export both CSV datasets."""
    try:
        output_files = (
            PROJECT_ROOT / "data" / "analytics" / PRODUCT_AFFINITY_SUMMARY_CSV,
            PROJECT_ROOT / "data" / "analytics" / PRODUCT_AFFINITY_METRICS_CSV,
            PROJECT_ROOT
            / "data"
            / "analytics"
            / PRODUCT_AFFINITY_METADATA_FILENAME,
        )
        if not overwrite:
            existing_files = [path for path in output_files if path.exists()]
            if existing_files:
                raise FileExistsError(existing_files[0])

        config = Neo4jConfig.from_env()
        with Neo4jClient(config) as client:
            client.verify_connectivity()
            analytics = AnalyticsService(client)
            exporter = AnalyticsExportService()

            fingerprint_before = read_delivered_order_product_fingerprint(client)
            summary = analytics.execute(PRODUCT_AFFINITY_SUMMARY_QUERY)
            if (
                len(summary) != 1
                or not set(PRODUCT_AFFINITY_SUMMARY_COLUMNS).issubset(summary.columns)
            ):
                raise ValueError(
                    "Product Affinity summary query must return one row with "
                    "total_delivered_orders."
                )

            metrics = analytics.execute(PRODUCT_AFFINITY_METRICS_QUERY)
            missing_columns = [
                column
                for column in PRODUCT_AFFINITY_COLUMNS
                if column not in metrics.columns
            ]
            if missing_columns and not metrics.empty:
                raise ValueError(
                    "Product Affinity query is missing columns: "
                    + ", ".join(missing_columns)
                )
            if metrics.empty:
                metrics = pd.DataFrame(columns=PRODUCT_AFFINITY_COLUMNS)

            fingerprint_after = read_delivered_order_product_fingerprint(client)
            if fingerprint_before != fingerprint_after:
                raise RuntimeError(
                    "Delivered order-product data changed during Product "
                    "Affinity extraction; no artifacts were exported."
                )
            metadata = create_product_affinity_metadata(fingerprint_after)

            summary_path = exporter.export(
                summary,
                PRODUCT_AFFINITY_SUMMARY_CSV,
                overwrite=overwrite,
            )
            metrics_path = exporter.export(
                metrics,
                PRODUCT_AFFINITY_METRICS_CSV,
                overwrite=overwrite,
            )
            metadata_path = write_product_affinity_metadata(
                PROJECT_ROOT
                / "data"
                / "analytics"
                / PRODUCT_AFFINITY_METADATA_FILENAME,
                metadata,
                overwrite=overwrite,
            )

        print(
            f"CSV output: {summary_path} "
            f"(dimensions: {summary.shape})"
        )
        print(
            f"CSV output: {metrics_path} "
            f"(dimensions: {metrics.shape})"
        )
        print(f"Metadata output: {metadata_path}")
        return 0
    except ConfigurationError as error:
        logger.error("%s", error)
        return 1
    except FileExistsError:
        logger.error(
            "A Product Affinity artifact already exists; pass --overwrite "
            "to replace the CSVs and metadata."
        )
        return 1
    except (Neo4jError, OSError, RuntimeError, TypeError, ValueError) as error:
        logger.error(
            "Product Affinity extraction failed (%s).",
            type(error).__name__,
        )
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing Product Affinity CSVs in data/analytics/.",
    )
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main(overwrite=arguments.overwrite))
