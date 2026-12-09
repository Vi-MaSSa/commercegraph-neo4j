"""Validate and transform Product Affinity query results for presentation."""

from dataclasses import dataclass
from math import isclose

import pandas as pd

from commercegraph.analytics.product_affinity_schema import (
    PRODUCT_AFFINITY_COLUMNS,
    PRODUCT_AFFINITY_COUNT_COLUMNS,
    PRODUCT_AFFINITY_ID_COLUMNS,
    PRODUCT_AFFINITY_SUMMARY_COLUMNS,
    PRODUCT_AFFINITY_VALUE_COLUMNS,
)


@dataclass(frozen=True)
class ProductAffinityAnalytics:
    """Validated affinity KPIs, rankings, directional associations, and pairs."""

    total_pairs: int
    total_delivered_orders: int
    ranking_by_cooccurrence: pd.DataFrame
    ranking_by_lift: pd.DataFrame
    ranking_by_confidence: pd.DataFrame
    pair_table: pd.DataFrame


def build_product_affinity(
    pair_metrics: pd.DataFrame,
    summary: pd.DataFrame,
    ranking_limit: int = 10,
) -> ProductAffinityAnalytics:
    """Validate pair metrics and create co-occurrence and directional rankings.

    Support and confidence are stored as proportions from zero to one. The
    returned display columns also include percentage values for charts/tables.
    """
    _require_columns(pair_metrics, PRODUCT_AFFINITY_COLUMNS, "pair metrics")
    _require_columns(
        summary,
        PRODUCT_AFFINITY_SUMMARY_COLUMNS,
        "summary",
    )
    if ranking_limit < 1:
        raise ValueError("Ranking limit must be greater than zero.")
    if len(summary) != 1:
        raise ValueError("Product Affinity summary must contain exactly one row.")

    total_delivered_orders = _validated_counts(
        summary["total_delivered_orders"],
        "total_delivered_orders",
        "summary",
    )
    if len(total_delivered_orders) != 1:
        raise ValueError("Product Affinity summary must contain one order count.")
    total_orders = int(total_delivered_orders.iloc[0])

    pairs = pair_metrics.copy()
    for column in PRODUCT_AFFINITY_ID_COLUMNS:
        values = pairs[column].astype("string")
        if values.isna().any() or values.str.strip().eq("").any():
            raise ValueError(f"Product Affinity '{column}' contains empty IDs.")
        pairs[column] = values

    if pairs.duplicated(list(PRODUCT_AFFINITY_ID_COLUMNS)).any():
        raise ValueError("Product Affinity data contains duplicate product pairs.")
    if pairs["product_1"].ge(pairs["product_2"]).any():
        raise ValueError(
            "Product pairs must be unique and ordered by product ID."
        )

    for column in PRODUCT_AFFINITY_COUNT_COLUMNS:
        pairs[column] = _validated_counts(pairs[column], column, "pair metrics")
    for column in PRODUCT_AFFINITY_VALUE_COLUMNS:
        pairs[column] = _validated_values(pairs[column], column)

    if not pairs.empty:
        if pairs["total_delivered_orders"].ne(total_orders).any():
            raise ValueError(
                "Pair metrics disagree with the delivered-order summary."
            )
        _validate_pair_denominators(pairs, total_orders)

    display_pairs = pairs.copy()
    display_pairs["pair_label"] = (
        display_pairs["product_1"].astype("string")
        + " + "
        + display_pairs["product_2"].astype("string")
    )
    display_pairs["support_percentage"] = display_pairs["support"] * 100
    display_pairs["confidence_1_to_2_percentage"] = (
        display_pairs["confidence_1_to_2"] * 100
    )
    display_pairs["confidence_2_to_1_percentage"] = (
        display_pairs["confidence_2_to_1"] * 100
    )

    ranking_by_cooccurrence = _build_ranking(
        display_pairs,
        sort_columns=(
            "orders_containing_both",
            "lift",
            "product_1",
            "product_2",
        ),
        ascending=(False, False, True, True),
        ranking_limit=ranking_limit,
    )
    ranking_by_lift = _build_ranking(
        display_pairs,
        sort_columns=(
            "lift",
            "orders_containing_both",
            "product_1",
            "product_2",
        ),
        ascending=(False, False, True, True),
        ranking_limit=ranking_limit,
    )
    ranking_by_confidence = _build_confidence_ranking(
        display_pairs,
        ranking_limit,
    )
    pair_table = _build_ranking(
        display_pairs,
        sort_columns=(
            "orders_containing_both",
            "lift",
            "product_1",
            "product_2",
        ),
        ascending=(False, False, True, True),
        ranking_limit=max(len(display_pairs), 1),
    )

    return ProductAffinityAnalytics(
        total_pairs=len(pairs),
        total_delivered_orders=total_orders,
        ranking_by_cooccurrence=ranking_by_cooccurrence,
        ranking_by_lift=ranking_by_lift,
        ranking_by_confidence=ranking_by_confidence,
        pair_table=pair_table,
    )


def _validate_pair_denominators(
    pairs: pd.DataFrame,
    total_orders: int,
) -> None:
    """Ensure counts and derived metrics agree with their denominators."""
    first_orders = pairs["orders_with_product_1"]
    second_orders = pairs["orders_with_product_2"]
    together = pairs["orders_containing_both"]

    if total_orders < 1:
        raise ValueError("Product pairs cannot exist without delivered orders.")
    if (
        first_orders.lt(1).any()
        or second_orders.lt(1).any()
        or together.lt(1).any()
        or first_orders.gt(total_orders).any()
        or second_orders.gt(total_orders).any()
        or together.gt(first_orders).any()
        or together.gt(second_orders).any()
    ):
        raise ValueError("Product Affinity order counts are inconsistent.")

    for row in pairs.to_dict(orient="records"):
        orders_with_product_1 = int(row["orders_with_product_1"])
        orders_with_product_2 = int(row["orders_with_product_2"])
        orders_containing_both = int(row["orders_containing_both"])
        row_total_orders = int(row["total_delivered_orders"])
        support = orders_containing_both / row_total_orders
        confidence_1_to_2 = orders_containing_both / orders_with_product_1
        confidence_2_to_1 = orders_containing_both / orders_with_product_2
        lift = (
            orders_containing_both
            * row_total_orders
            / (orders_with_product_1 * orders_with_product_2)
        )
        expected = (
            ("support", support),
            ("confidence_1_to_2", confidence_1_to_2),
            ("confidence_2_to_1", confidence_2_to_1),
            ("lift", lift),
        )
        for column, value in expected:
            if not isclose(
                float(row[column]),
                value,
                rel_tol=1e-6,
                abs_tol=1e-9,
            ):
                raise ValueError(
                    f"Product Affinity '{column}' disagrees with its counts."
                )


def _build_confidence_ranking(
    pairs: pd.DataFrame,
    ranking_limit: int,
) -> pd.DataFrame:
    forward = pd.DataFrame(
        {
            "source_product": pairs["product_1"],
            "target_product": pairs["product_2"],
            "orders_with_source": pairs["orders_with_product_1"],
            "orders_with_target": pairs["orders_with_product_2"],
            "orders_containing_both": pairs["orders_containing_both"],
            "confidence": pairs["confidence_1_to_2"],
        }
    )
    reverse = pd.DataFrame(
        {
            "source_product": pairs["product_2"],
            "target_product": pairs["product_1"],
            "orders_with_source": pairs["orders_with_product_2"],
            "orders_with_target": pairs["orders_with_product_1"],
            "orders_containing_both": pairs["orders_containing_both"],
            "confidence": pairs["confidence_2_to_1"],
        }
    )
    directions = pd.concat((forward, reverse), ignore_index=True)
    directions["association_label"] = (
        directions["source_product"].astype("string")
        + " → "
        + directions["target_product"].astype("string")
    )
    directions["confidence_percentage"] = directions["confidence"] * 100
    return _build_ranking(
        directions,
        sort_columns=(
            "confidence",
            "orders_containing_both",
            "source_product",
            "target_product",
        ),
        ascending=(False, False, True, True),
        ranking_limit=ranking_limit,
    )


def _build_ranking(
    dataframe: pd.DataFrame,
    sort_columns: tuple[str, ...],
    ascending: tuple[bool, ...],
    ranking_limit: int,
) -> pd.DataFrame:
    ranking = (
        dataframe.sort_values(
            list(sort_columns),
            ascending=list(ascending),
            kind="stable",
        )
        .head(ranking_limit)
        .reset_index(drop=True)
    )
    ranking.insert(0, "rank", range(1, len(ranking) + 1))
    return ranking


def _validated_counts(
    values: pd.Series,
    column: str,
    dataset: str,
) -> pd.Series:
    numeric_values = _validated_numeric(values, column, dataset)
    if numeric_values.mod(1).ne(0).any():
        raise ValueError(f"Product Affinity '{column}' counts must be whole numbers.")
    try:
        return numeric_values.astype("int64")
    except (OverflowError, TypeError, ValueError) as error:
        raise ValueError(
            f"Product Affinity '{column}' counts are outside the supported range."
        ) from error


def _validated_values(values: pd.Series, column: str) -> pd.Series:
    return _validated_numeric(values, column, "pair metrics")


def _validated_numeric(
    values: pd.Series,
    column: str,
    dataset: str,
) -> pd.Series:
    try:
        numeric_values = pd.to_numeric(values, errors="raise").astype("float64")
    except (OverflowError, TypeError, ValueError) as error:
        raise ValueError(
            f"Product Affinity '{column}' in {dataset} must be numeric."
        ) from error

    if (
        numeric_values.isna().any()
        or numeric_values.isin((float("inf"), float("-inf"))).any()
        or numeric_values.lt(0).any()
    ):
        raise ValueError(
            f"Product Affinity '{column}' in {dataset} contains invalid values."
        )
    return numeric_values


def _require_columns(
    dataframe: pd.DataFrame,
    columns: tuple[str, ...],
    dataset: str,
) -> None:
    missing_columns = [column for column in columns if column not in dataframe]
    if missing_columns:
        raise ValueError(
            f"Product Affinity {dataset} is missing columns: "
            + ", ".join(missing_columns)
        )
