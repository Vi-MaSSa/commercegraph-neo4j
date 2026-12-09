"""Load and validate analytics CSVs for the dashboard."""

from math import isclose
from pathlib import Path

import pandas as pd

from commercegraph.analytics.product_affinity_schema import (
    PRODUCT_AFFINITY_COUNT_COLUMNS,
    PRODUCT_AFFINITY_ID_COLUMNS,
    PRODUCT_AFFINITY_METRICS_CSV,
    PRODUCT_AFFINITY_SUMMARY_COLUMNS,
    PRODUCT_AFFINITY_SUMMARY_CSV,
    PRODUCT_AFFINITY_VALUE_COLUMNS,
)
from commercegraph.analytics.product_recommendation_schema import (
    PRODUCT_RECOMMENDATION_HISTORY_CSV,
    PRODUCT_RECOMMENDATION_METADATA_CSV,
    PRODUCT_RECOMMENDATIONS_CSV,
)


class DashboardDataError(ValueError):
    """Raised when an analytics CSV is present but invalid."""


class DashboardDataLoader:
    """Load analytics data from the project's ``data/analytics`` directory."""

    def __init__(self, analytics_dir: Path | None = None) -> None:
        """Create a loader for the project's analytics output directory.

        Args:
            analytics_dir: Optional alternate directory, useful for tests.
        """
        default_dir = Path(__file__).resolve().parents[3] / "data" / "analytics"
        self._analytics_dir = (analytics_dir or default_dir).resolve()

    def load_node_inventory(self) -> pd.DataFrame:
        """Load validated per-label node counts.

        Raises:
            FileNotFoundError: If ``database_inventory.csv`` is absent.
            DashboardDataError: If the file cannot be parsed or is invalid.
        """
        return self._load_csv(
            "database_inventory.csv",
            text_columns=("label",),
            count_columns=("total",),
            unique_columns=("label",),
        )

    def load_total_node_count(self) -> int | None:
        """Load the exact total node count when its CSV is available.

        Returns:
            The total number of nodes, or ``None`` if its CSV is absent.

        Raises:
            DashboardDataError: If the CSV is present but invalid.
        """
        filename = "database_total_nodes.csv"
        if not (self._analytics_dir / filename).is_file():
            return None

        dataframe = self._load_csv(
            filename,
            text_columns=(),
            count_columns=("total_nodes",),
        )
        if len(dataframe) != 1:
            raise DashboardDataError(
                f"Analytics CSV '{filename}' must contain exactly one row."
            )
        return int(dataframe["total_nodes"].iloc[0])

    def load_relationship_inventory(self) -> pd.DataFrame | None:
        """Load relationship counts when the optional CSV is available.

        Returns:
            The validated relationship inventory, or ``None`` if it is absent.

        Raises:
            DashboardDataError: If the file is present but invalid.
        """
        filename = "relationship_inventory.csv"
        if not (self._analytics_dir / filename).is_file():
            return None
        return self._load_csv(
            filename,
            text_columns=("relationship",),
            count_columns=("relationship_count",),
        )

    def load_customer_purchase_behavior(self) -> pd.DataFrame | None:
        """Load validated per-customer purchasing metrics when available."""
        filename = "customer_purchase_behavior.csv"
        if not (self._analytics_dir / filename).is_file():
            return None
        return self._load_csv(
            filename,
            text_columns=("customer_id",),
            count_columns=(
                "total_orders",
                "total_units",
                "total_product_lines",
                "cancelled_orders",
                "delivered_orders",
            ),
            numeric_columns=(
                "gross_order_value",
                "delivered_order_value",
                "average_delivered_order_value",
            ),
            unique_columns=("customer_id",),
        )

    def load_customer_segmentation(self) -> pd.DataFrame | None:
        """Load validated customer segments when the CSV is available."""
        filename = "customer_segmentation.csv"
        if not (self._analytics_dir / filename).is_file():
            return None
        return self._load_csv(
            filename,
            text_columns=("customer_id", "customer_segment"),
            count_columns=(
                "total_orders",
                "delivered_orders",
                "cancelled_orders",
            ),
            numeric_columns=("delivered_value",),
            unique_columns=("customer_id",),
        )

    def load_supplier_product_coverage(self) -> pd.DataFrame | None:
        """Load supplier coverage by distinct products when available."""
        filename = "supplier_product_coverage.csv"
        if not (self._analytics_dir / filename).is_file():
            return None
        return self._load_csv(
            filename,
            text_columns=("supplier_id",),
            count_columns=("supplied_products", "total_products"),
            unique_columns=("supplier_id",),
            numeric_columns=("catalog_coverage_percentage",),
        )

    def load_product_supplier_dependency(self) -> pd.DataFrame | None:
        """Load each product's supplier count and dependency classification."""
        filename = "product_supplier_dependency.csv"
        if not (self._analytics_dir / filename).is_file():
            return None
        return self._load_csv(
            filename,
            text_columns=("product_id", "dependency_status"),
            count_columns=("supplier_count",),
            unique_columns=("product_id",),
        )

    def load_supplier_concentration(self) -> pd.DataFrame | None:
        """Load supplier shares of product-supplier associations."""
        filename = "supplier_concentration.csv"
        if not (self._analytics_dir / filename).is_file():
            return None
        return self._load_csv(
            filename,
            text_columns=("supplier_id",),
            count_columns=(
                "supplied_products",
                "total_supplier_product_associations",
            ),
            unique_columns=("supplier_id",),
            numeric_columns=("supplier_share_percentage",),
        )

    def load_supplier_hhi(self) -> pd.DataFrame | None:
        """Load the HHI index and classification when available."""
        filename = "supplier_hhi.csv"
        if not (self._analytics_dir / filename).is_file():
            return None
        dataframe = self._load_csv(
            filename,
            text_columns=("concentration_level",),
            count_columns=("total_associations", "total_suppliers"),
            numeric_columns=("hhi_index",),
        )
        if len(dataframe) != 1:
            raise DashboardDataError(
                f"Analytics CSV '{filename}' must contain exactly one row."
            )
        return dataframe

    def load_product_performance(self) -> pd.DataFrame | None:
        """Load per-product catalog and delivered-order performance."""
        filename = "product_performance.csv"
        if not (self._analytics_dir / filename).is_file():
            return None
        return self._load_csv(
            filename,
            text_columns=("product_id",),
            count_columns=("delivered_orders", "units_sold"),
            numeric_columns=(
                "delivered_order_value",
                "average_unit_sale_price",
            ),
            optional_numeric_columns=("current_product_price",),
            unique_columns=("product_id",),
        )

    def load_product_affinity_metrics(self) -> pd.DataFrame | None:
        """Load all validated, canonical product-pair metrics when available."""
        filename = PRODUCT_AFFINITY_METRICS_CSV
        if not (self._analytics_dir / filename).is_file():
            return None
        return self._load_csv(
            filename,
            text_columns=PRODUCT_AFFINITY_ID_COLUMNS,
            count_columns=PRODUCT_AFFINITY_COUNT_COLUMNS,
            numeric_columns=PRODUCT_AFFINITY_VALUE_COLUMNS,
            allow_empty=True,
        )

    def load_product_affinity_summary(self) -> pd.DataFrame | None:
        """Load the delivered-order denominator, even when no pairs exist."""
        filename = PRODUCT_AFFINITY_SUMMARY_CSV
        if not (self._analytics_dir / filename).is_file():
            return None
        dataframe = self._load_csv(
            filename,
            text_columns=(),
            count_columns=PRODUCT_AFFINITY_SUMMARY_COLUMNS,
        )
        if len(dataframe) != 1:
            raise DashboardDataError(
                f"Analytics CSV '{filename}' must contain exactly one row."
            )
        return dataframe

    def load_product_recommendation_history(self) -> pd.DataFrame | None:
        """Load validated delivered-order product history for each customer."""
        filename = PRODUCT_RECOMMENDATION_HISTORY_CSV
        if not (self._analytics_dir / filename).is_file():
            return None
        dataframe = self._load_csv(
            filename,
            text_columns=("customer_id",),
            count_columns=("delivered_orders_with_product",),
            optional_text_columns=("product_id", "product_name"),
            allow_empty=True,
        )
        if dataframe.duplicated(["customer_id", "product_id"]).any():
            raise DashboardDataError(
                f"Analytics CSV '{filename}' has duplicate customer products."
            )
        has_product = dataframe["product_id"].notna()
        if (
            dataframe.loc[
                has_product,
                "delivered_orders_with_product",
            ].lt(1).any()
            or dataframe.loc[
                ~has_product,
                "delivered_orders_with_product",
            ].ne(0).any()
        ):
            raise DashboardDataError(
                f"Analytics CSV '{filename}' has inconsistent history rows."
            )
        return dataframe

    def load_product_recommendations(self) -> pd.DataFrame | None:
        """Load validated, ranked customer-product recommendations."""
        filename = PRODUCT_RECOMMENDATIONS_CSV
        if not (self._analytics_dir / filename).is_file():
            return None
        dataframe = self._load_csv(
            filename,
            text_columns=(
                "customer_id",
                "recommended_product_id",
                "source_product_id",
                "recommendation_reason",
                "supporting_source_product_ids",
            ),
            count_columns=(
                "co_occurrence",
                "recommendation_rank",
                "supporting_cooccurrence",
                "supporting_source_count",
            ),
            numeric_columns=(
                "recommendation_score",
                "support",
                "confidence",
                "lift",
                "max_association_score",
                "mean_association_score",
            ),
            optional_text_columns=(
                "recommended_product_name",
                "source_product_name",
            ),
            allow_empty=True,
        )
        if (
            dataframe["recommendation_score"].gt(100).any()
            or dataframe["support"].gt(1).any()
            or dataframe["confidence"].gt(1).any()
            or dataframe["lift"].le(0).any()
            or dataframe["recommendation_rank"].lt(1).any()
            or dataframe["supporting_source_count"].lt(1).any()
        ):
            raise DashboardDataError(
                f"Analytics CSV '{filename}' has out-of-range values."
            )
        if dataframe.duplicated(
            ["customer_id", "recommended_product_id"]
        ).any() or dataframe.duplicated(
            ["customer_id", "recommendation_rank"]
        ).any():
            raise DashboardDataError(
                f"Analytics CSV '{filename}' has duplicate recommendations."
            )
        return dataframe

    def load_product_recommendation_metadata(self) -> pd.DataFrame | None:
        """Load the single-row configuration and counts for the last batch."""
        filename = PRODUCT_RECOMMENDATION_METADATA_CSV
        if not (self._analytics_dir / filename).is_file():
            return None
        dataframe = self._load_csv(
            filename,
            text_columns=(),
            count_columns=(
                "requested_top_n",
                "min_cooccurrence",
                "customer_count",
                "customers_with_history",
                "recommendation_count",
            ),
            numeric_columns=(
                "confidence_weight",
                "lift_weight",
                "cooccurrence_weight",
                "lift_cap",
                "cooccurrence_cap",
                "max_association_weight",
                "mean_association_weight",
            ),
        )
        if len(dataframe) != 1:
            raise DashboardDataError(
                f"Analytics CSV '{filename}' must contain exactly one row."
            )
        if (
            dataframe["requested_top_n"].lt(1).any()
            or dataframe["min_cooccurrence"].lt(1).any()
            or dataframe["lift_cap"].le(1).any()
            or dataframe["cooccurrence_cap"].le(0).any()
        ):
            raise DashboardDataError(
                f"Analytics CSV '{filename}' has invalid configuration values."
            )
        weights = dataframe.iloc[0]
        if not isclose(
            weights["confidence_weight"]
            + weights["lift_weight"]
            + weights["cooccurrence_weight"],
            1.0,
            abs_tol=1e-9,
        ) or not isclose(
            weights["max_association_weight"]
            + weights["mean_association_weight"],
            1.0,
            abs_tol=1e-9,
        ):
            raise DashboardDataError(
                f"Analytics CSV '{filename}' has unnormalized weights."
            )
        return dataframe

    def _load_csv(
        self,
        filename: str,
        text_columns: tuple[str, ...],
        count_columns: tuple[str, ...],
        unique_columns: tuple[str, ...] = (),
        numeric_columns: tuple[str, ...] = (),
        optional_numeric_columns: tuple[str, ...] = (),
        optional_text_columns: tuple[str, ...] = (),
        allow_empty: bool = False,
    ) -> pd.DataFrame:
        path = self._analytics_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Analytics CSV not found: {filename}")

        try:
            dataframe = pd.read_csv(path, encoding="utf-8")
        except (
            OSError,
            UnicodeError,
            pd.errors.EmptyDataError,
            pd.errors.ParserError,
        ) as error:
            raise DashboardDataError(
                f"Analytics CSV '{filename}' could not be read."
            ) from error

        if dataframe.columns.duplicated().any():
            raise DashboardDataError(
                f"Analytics CSV '{filename}' has duplicate column names."
            )
        if dataframe.empty and not allow_empty:
            raise DashboardDataError(f"Analytics CSV '{filename}' has no rows.")

        required_columns = (
            *text_columns,
            *count_columns,
            *numeric_columns,
            *optional_numeric_columns,
            *optional_text_columns,
        )
        missing_columns = [
            column for column in required_columns
            if column not in dataframe.columns
        ]
        if missing_columns:
            raise DashboardDataError(
                f"Analytics CSV '{filename}' is missing columns: "
                + ", ".join(missing_columns)
            )

        for column in text_columns:
            values = dataframe[column].astype("string")
            if values.isna().any() or values.str.strip().eq("").any():
                raise DashboardDataError(
                    f"Analytics CSV '{filename}' has empty '{column}' values."
                )
            dataframe[column] = values

        for column in optional_text_columns:
            values = dataframe[column].astype("string")
            if (
                values.notna()
                & values.str.strip().eq("").fillna(False)
            ).any():
                raise DashboardDataError(
                    f"Analytics CSV '{filename}' has empty '{column}' values."
                )
            dataframe[column] = values

        for column in unique_columns:
            if dataframe[column].duplicated().any():
                raise DashboardDataError(
                    f"Analytics CSV '{filename}' has duplicate '{column}' values."
                )

        for column in (
            *count_columns,
            *numeric_columns,
            *optional_numeric_columns,
        ):
            try:
                values = pd.to_numeric(dataframe[column], errors="raise")
            except (TypeError, ValueError) as error:
                raise DashboardDataError(
                    f"Analytics CSV '{filename}' has non-numeric '{column}' values."
                ) from error
            if (
                (
                    column not in optional_numeric_columns
                    and values.isna().any()
                )
                or values.isin((float("inf"), float("-inf"))).any()
                or values.lt(0).any()
            ):
                raise DashboardDataError(
                    f"Analytics CSV '{filename}' has invalid '{column}' values."
                )
            if column in count_columns:
                if values.mod(1).ne(0).any():
                    raise DashboardDataError(
                        f"Analytics CSV '{filename}' has invalid '{column}' counts."
                    )
                dataframe[column] = values.astype("int64")
            else:
                dataframe[column] = values.astype("float64")

        return dataframe
