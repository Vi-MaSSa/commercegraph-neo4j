"""Generate and export batch customer product recommendations."""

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
    PRODUCT_AFFINITY_METRICS_CSV,
    PRODUCT_AFFINITY_SUMMARY_QUERY,
    PRODUCT_AFFINITY_SUMMARY_CSV,
)
from commercegraph.analytics.product_recommendation_schema import (  # noqa: E402
    PRODUCT_RECOMMENDATION_CATALOG_QUERY,
    PRODUCT_RECOMMENDATION_HISTORY_CSV,
    PRODUCT_RECOMMENDATION_HISTORY_QUERY,
    PRODUCT_RECOMMENDATION_METADATA_COLUMNS,
    PRODUCT_RECOMMENDATION_METADATA_CSV,
    PRODUCT_RECOMMENDATIONS_CSV,
)
from commercegraph.analytics.product_recommendation_service import (  # noqa: E402
    ProductRecommendationService,
    RecommendationScoringConfig,
)
from commercegraph.config import ConfigurationError, Neo4jConfig  # noqa: E402
from commercegraph.dashboard.data_loader import DashboardDataLoader  # noqa: E402
from commercegraph.dashboard.product_affinity import (  # noqa: E402
    build_product_affinity,
)
from commercegraph.database.neo4j_client import Neo4jClient  # noqa: E402
from commercegraph.integrity.neo4j_fingerprint import (  # noqa: E402
    read_delivered_order_product_fingerprint,
)
from commercegraph.integrity.product_affinity_metadata import (  # noqa: E402
    PRODUCT_AFFINITY_METADATA_FILENAME,
    validate_product_affinity_artifacts,
)

logger = logging.getLogger(__name__)
OUTPUT_FILES = (
    PRODUCT_RECOMMENDATIONS_CSV,
    PRODUCT_RECOMMENDATION_HISTORY_CSV,
    PRODUCT_RECOMMENDATION_METADATA_CSV,
)


def ensure_outputs_available(output_dir: Path, overwrite: bool) -> None:
    """Prevent partial batch exports when an existing output is protected."""
    if overwrite:
        return
    existing = [
        output_dir / filename
        for filename in OUTPUT_FILES
        if (output_dir / filename).exists()
    ]
    if existing:
        raise FileExistsError(existing[0])


def main(
    overwrite: bool = False,
    top_n: int = 10,
    scoring_config: RecommendationScoringConfig | None = None,
    output_dir: Path | None = None,
) -> int:
    """Run read-only graph queries and export customer recommendations."""
    try:
        config = scoring_config or RecommendationScoringConfig()
        config.validate()
        if top_n < 1:
            raise ValueError("top_n must be at least one.")

        resolved_output_dir = output_dir or PROJECT_ROOT / "data" / "analytics"
        if not resolved_output_dir.is_absolute():
            resolved_output_dir = PROJECT_ROOT / resolved_output_dir
        resolved_output_dir = resolved_output_dir.resolve()
        ensure_outputs_available(resolved_output_dir, overwrite)

        data_loader = DashboardDataLoader(
            PROJECT_ROOT / "data" / "analytics"
        )
        with Neo4jClient(Neo4jConfig.from_env()) as client:
            client.verify_connectivity()
            current_fingerprint = read_delivered_order_product_fingerprint(
                client
            )
            affinity_artifact_paths = (
                PROJECT_ROOT
                / "data"
                / "analytics"
                / PRODUCT_AFFINITY_METRICS_CSV,
                PROJECT_ROOT
                / "data"
                / "analytics"
                / PRODUCT_AFFINITY_SUMMARY_CSV,
            )
            integrity = validate_product_affinity_artifacts(
                PROJECT_ROOT
                / "data"
                / "analytics"
                / PRODUCT_AFFINITY_METADATA_FILENAME,
                current_fingerprint,
                affinity_artifact_paths,
            )
            if not integrity.is_valid:
                logger.error(
                    "Product Affinity integrity validation failed [%s]: %s",
                    integrity.status.value,
                    integrity.message,
                )
                return 1

            affinity_pairs = data_loader.load_product_affinity_metrics()
            saved_affinity_summary = data_loader.load_product_affinity_summary()
            if affinity_pairs is None or saved_affinity_summary is None:
                raise FileNotFoundError(
                    "Product Affinity CSVs are required; run "
                    "scripts/run_product_affinity.py first."
                )

            analytics = AnalyticsService(client)
            current_summary = analytics.execute(
                PRODUCT_AFFINITY_SUMMARY_QUERY
            )
            if (
                len(current_summary) != 1
                or "total_delivered_orders" not in current_summary.columns
            ):
                raise ValueError(
                    "The delivered-order summary query returned invalid data."
                )
            saved_count = int(
                saved_affinity_summary["total_delivered_orders"].iloc[0]
            )
            current_count = int(
                current_summary["total_delivered_orders"].iloc[0]
            )
            if saved_count != current_count:
                raise ValueError(
                    "Product Affinity CSVs do not match the current delivered-order "
                    "count. Refresh Product Affinity before generating recommendations."
                )
            build_product_affinity(affinity_pairs, current_summary)

            histories = analytics.execute(PRODUCT_RECOMMENDATION_HISTORY_QUERY)
            catalog = analytics.execute(PRODUCT_RECOMMENDATION_CATALOG_QUERY)
            recommendations = ProductRecommendationService().generate(
                histories=histories,
                pair_metrics=affinity_pairs,
                affinity_summary=current_summary,
                product_catalog=catalog,
                top_n=top_n,
                config=config,
            )

        history_customer_count = (
            int(histories["customer_id"].nunique())
            if "customer_id" in histories
            else 0
        )
        customers_with_history = (
            int(
                histories.loc[
                    histories["product_id"].notna(),
                    "customer_id",
                ].nunique()
            )
            if "product_id" in histories
            else 0
        )
        metadata = pd.DataFrame(
            [
                {
                    "requested_top_n": top_n,
                    "min_cooccurrence": config.min_cooccurrence,
                    "confidence_weight": config.confidence_weight,
                    "lift_weight": config.lift_weight,
                    "cooccurrence_weight": config.cooccurrence_weight,
                    "lift_cap": config.lift_cap,
                    "cooccurrence_cap": config.cooccurrence_cap,
                    "max_association_weight": config.max_association_weight,
                    "mean_association_weight": config.mean_association_weight,
                    "customer_count": history_customer_count,
                    "customers_with_history": customers_with_history,
                    "recommendation_count": len(recommendations),
                }
            ],
            columns=PRODUCT_RECOMMENDATION_METADATA_COLUMNS,
        )

        exporter = AnalyticsExportService(resolved_output_dir)
        outputs = (
            (
                recommendations,
                PRODUCT_RECOMMENDATIONS_CSV,
            ),
            (
                histories,
                PRODUCT_RECOMMENDATION_HISTORY_CSV,
            ),
            (
                metadata,
                PRODUCT_RECOMMENDATION_METADATA_CSV,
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
        logger.info(
            "Generated %d recommendations for %d customers "
            "(%d customers with delivered purchase history; top_n=%d, "
            "min_cooccurrence=%d).",
            len(recommendations),
            history_customer_count,
            customers_with_history,
            top_n,
            config.min_cooccurrence,
        )
        return 0
    except ConfigurationError as error:
        logger.error("%s", error)
        return 1
    except FileExistsError:
        logger.error(
            "A Product Recommendation CSV already exists; pass --overwrite "
            "to replace the batch outputs."
        )
        return 1
    except Neo4jError as error:
        logger.error(
            "Product Recommendation query failed (%s).",
            type(error).__name__,
        )
        return 1
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        logger.error("Product Recommendation failed: %s", error)
        return 1


def _positive_integer(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be at least one")
    return parsed


def _nonnegative_float(value: str) -> float:
    parsed = float(value)
    if parsed < 0:
        raise argparse.ArgumentTypeError("must be non-negative")
    return parsed


def _positive_float(value: str) -> float:
    parsed = float(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return parsed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--top-n",
        type=_positive_integer,
        default=10,
        help="Maximum recommendations per customer (default: 10).",
    )
    parser.add_argument(
        "--min-cooccurrence",
        type=_positive_integer,
        default=2,
        help="Minimum delivered orders containing a pair (default: 2).",
    )
    parser.add_argument(
        "--confidence-weight",
        type=_nonnegative_float,
        default=0.50,
    )
    parser.add_argument(
        "--lift-weight",
        type=_nonnegative_float,
        default=0.30,
    )
    parser.add_argument(
        "--cooccurrence-weight",
        type=_nonnegative_float,
        default=0.20,
    )
    parser.add_argument("--lift-cap", type=_positive_float, default=5.0)
    parser.add_argument(
        "--cooccurrence-cap",
        type=_positive_float,
        default=5.0,
    )
    parser.add_argument(
        "--max-association-weight",
        type=_nonnegative_float,
        default=0.70,
    )
    parser.add_argument(
        "--mean-association-weight",
        type=_nonnegative_float,
        default=0.30,
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing Product Recommendation CSVs.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "data" / "analytics",
        help=(
            "Directory for the three output CSVs; use separate directories "
            "to compare scoring or threshold experiments."
        ),
    )
    arguments = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    scoring_config = RecommendationScoringConfig(
        min_cooccurrence=arguments.min_cooccurrence,
        confidence_weight=arguments.confidence_weight,
        lift_weight=arguments.lift_weight,
        cooccurrence_weight=arguments.cooccurrence_weight,
        lift_cap=arguments.lift_cap,
        cooccurrence_cap=arguments.cooccurrence_cap,
        max_association_weight=arguments.max_association_weight,
        mean_association_weight=arguments.mean_association_weight,
    )
    raise SystemExit(
        main(
            overwrite=arguments.overwrite,
            top_n=arguments.top_n,
            scoring_config=scoring_config,
            output_dir=arguments.output_dir,
        )
    )
