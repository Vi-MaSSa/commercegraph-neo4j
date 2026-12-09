"""Transform product performance query results for dashboard presentation."""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class ProductAnalyticsMetrics:
    """Validated product KPIs, rankings, price comparison, and detail table."""

    total_products: int
    products_with_delivered_sales: int
    products_without_delivered_sales: int
    total_units_sold: int
    delivered_order_value: float
    average_effective_unit_price: float | None
    ranking_by_value: pd.DataFrame
    ranking_by_units: pd.DataFrame
    price_comparison: pd.DataFrame
    product_table: pd.DataFrame


def build_product_analytics(
    performance: pd.DataFrame,
    ranking_limit: int = 10,
) -> ProductAnalyticsMetrics:
    """Validate product results and derive delivered-order metrics.

    ``current_product_price`` is the catalog price. ``average_unit_sale_price``
    comes from the ``CONTAINS.unit_price`` transaction property.
    """
    required_columns = (
        "product_id",
        "current_product_price",
        "delivered_orders",
        "units_sold",
        "delivered_order_value",
        "average_unit_sale_price",
    )
    _require_columns(performance, required_columns)
    if performance.empty:
        raise ValueError("Product performance data contains no rows.")
    if ranking_limit < 1:
        raise ValueError("Ranking limit must be greater than zero.")

    products = performance.copy()
    product_ids = products["product_id"].astype("string")
    if product_ids.isna().any() or product_ids.str.strip().eq("").any():
        raise ValueError("Product performance data contains an empty product ID.")
    if product_ids.duplicated().any():
        raise ValueError("Product performance data contains duplicate products.")
    products["product_id"] = product_ids

    for column in ("delivered_orders", "units_sold"):
        values = _validated_numeric(products[column], column)
        if values.mod(1).ne(0).any():
            raise ValueError(f"Product performance '{column}' must be whole numbers.")
        products[column] = values.astype("int64")

    products["delivered_order_value"] = _validated_numeric(
        products["delivered_order_value"],
        "delivered_order_value",
    )
    products["average_unit_sale_price"] = _validated_numeric(
        products["average_unit_sale_price"],
        "average_unit_sale_price",
    )
    products["current_product_price"] = _validated_numeric(
        products["current_product_price"],
        "current_product_price",
        allow_missing=True,
    )

    has_delivered_sales = products["delivered_orders"].gt(0)
    total_units_sold = int(products["units_sold"].sum())
    delivered_order_value = float(products["delivered_order_value"].sum())
    products_with_delivered_sales = int(has_delivered_sales.sum())

    ranking_by_value = _build_ranking(
        products.loc[has_delivered_sales],
        "delivered_order_value",
        ranking_limit,
    )
    ranking_by_units = _build_ranking(
        products.loc[has_delivered_sales],
        "units_sold",
        ranking_limit,
    )
    price_comparison = (
        products.loc[
            has_delivered_sales & products["current_product_price"].notna(),
            [
                "product_id",
                "current_product_price",
                "average_unit_sale_price",
            ],
        ]
        .sort_values("product_id", kind="stable")
        .reset_index(drop=True)
    )
    product_table = products.sort_values(
        ["delivered_order_value", "units_sold", "product_id"],
        ascending=[False, False, True],
        kind="stable",
    ).reset_index(drop=True)

    return ProductAnalyticsMetrics(
        total_products=len(products),
        products_with_delivered_sales=products_with_delivered_sales,
        products_without_delivered_sales=(
            len(products) - products_with_delivered_sales
        ),
        total_units_sold=total_units_sold,
        delivered_order_value=delivered_order_value,
        average_effective_unit_price=(
            delivered_order_value / total_units_sold
            if total_units_sold
            else None
        ),
        ranking_by_value=ranking_by_value,
        ranking_by_units=ranking_by_units,
        price_comparison=price_comparison,
        product_table=product_table,
    )


def _build_ranking(
    products: pd.DataFrame,
    metric_column: str,
    ranking_limit: int,
) -> pd.DataFrame:
    ranking = products.sort_values(
        [metric_column, "product_id"],
        ascending=[False, True],
        kind="stable",
    ).head(ranking_limit).reset_index(drop=True)
    ranking.insert(0, "rank", range(1, len(ranking) + 1))
    return ranking


def _validated_numeric(
    values: pd.Series,
    column: str,
    allow_missing: bool = False,
) -> pd.Series:
    try:
        numeric_values = pd.to_numeric(values, errors="raise")
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"Product performance '{column}' contains non-numeric values."
        ) from error

    invalid_values = (
        numeric_values.isin((float("inf"), float("-inf")))
        | numeric_values.lt(0)
    )
    if not allow_missing:
        invalid_values = invalid_values | numeric_values.isna()
    if invalid_values.any():
        raise ValueError(f"Product performance '{column}' contains invalid values.")
    return numeric_values.astype("float64")


def _require_columns(
    dataframe: pd.DataFrame,
    columns: tuple[str, ...],
) -> None:
    missing_columns = [column for column in columns if column not in dataframe]
    if missing_columns:
        raise ValueError(
            "Product performance data is missing columns: "
            + ", ".join(missing_columns)
        )
