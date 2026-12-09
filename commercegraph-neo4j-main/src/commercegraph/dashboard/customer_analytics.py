"""Transform customer analytics query results for dashboard presentation."""

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class CustomerBehaviorMetrics:
    """Aggregated customer KPIs and the delivered-value ranking."""

    total_customers: int
    customers_with_orders: int
    total_orders: int
    gross_order_value: float
    delivered_order_value: float
    average_delivered_order_value: float | None
    ranking: pd.DataFrame


def build_customer_behavior_metrics(
    behavior: pd.DataFrame,
    ranking_limit: int = 10,
) -> CustomerBehaviorMetrics:
    """Aggregate validated customer purchase results and rank delivered value.

    Gross order value includes all order statuses. Delivered value and its
    average include only orders marked as delivered by the source query.
    """
    required_columns = (
        "customer_id",
        "total_orders",
        "delivered_orders",
        "gross_order_value",
        "delivered_order_value",
    )
    _require_columns(behavior, required_columns, "customer behavior")
    if behavior.empty:
        raise ValueError("Customer behavior data contains no rows.")
    if behavior["customer_id"].isna().any():
        raise ValueError("Customer behavior data contains an empty customer ID.")
    if behavior["customer_id"].duplicated().any():
        raise ValueError("Customer behavior data contains duplicate customers.")
    if ranking_limit < 1:
        raise ValueError("Ranking limit must be greater than zero.")

    total_orders = pd.to_numeric(behavior["total_orders"], errors="raise")
    delivered_orders = pd.to_numeric(
        behavior["delivered_orders"], errors="raise"
    )
    gross_values = pd.to_numeric(
        behavior["gross_order_value"], errors="raise"
    )
    delivered_values = pd.to_numeric(
        behavior["delivered_order_value"], errors="raise"
    )
    numeric_columns = (
        total_orders,
        delivered_orders,
        gross_values,
        delivered_values,
    )
    if any(
        values.isna().any()
        or values.isin((float("inf"), float("-inf"))).any()
        or values.lt(0).any()
        for values in numeric_columns
    ):
        raise ValueError("Customer behavior data contains invalid values.")
    if total_orders.mod(1).ne(0).any() or delivered_orders.mod(1).ne(0).any():
        raise ValueError("Customer order counts must be whole numbers.")

    ranking = behavior.loc[
        delivered_orders.gt(0),
        ["customer_id", "delivered_orders", "delivered_order_value"],
    ].copy()
    ranking = ranking.sort_values(
        ["delivered_order_value", "customer_id"],
        ascending=[False, True],
        kind="stable",
    ).head(ranking_limit).reset_index(drop=True)
    ranking.insert(0, "rank", range(1, len(ranking) + 1))

    delivered_order_count = int(delivered_orders.sum())
    delivered_order_value = float(delivered_values.sum())
    return CustomerBehaviorMetrics(
        total_customers=len(behavior),
        customers_with_orders=int(total_orders.gt(0).sum()),
        total_orders=int(total_orders.sum()),
        gross_order_value=float(gross_values.sum()),
        delivered_order_value=delivered_order_value,
        average_delivered_order_value=(
            delivered_order_value / delivered_order_count
            if delivered_order_count
            else None
        ),
        ranking=ranking,
    )


def build_segment_distribution(
    segmentation: pd.DataFrame,
    behavior: pd.DataFrame,
) -> pd.DataFrame:
    """Count customers per segment and ensure both exports cover the same set."""
    required_columns = ("customer_id", "customer_segment")
    _require_columns(segmentation, required_columns, "customer segmentation")
    if segmentation.empty:
        raise ValueError("Customer segmentation data contains no rows.")
    if segmentation["customer_id"].isna().any():
        raise ValueError("Customer segmentation data contains an empty customer ID.")
    if segmentation["customer_id"].duplicated().any():
        raise ValueError("Customer segmentation data contains duplicate customers.")
    if set(segmentation["customer_id"]) != set(behavior["customer_id"]):
        raise ValueError(
            "Customer behavior and segmentation CSVs cover different customers; "
            "rerun the customer analytics extraction."
        )

    return (
        segmentation.groupby("customer_segment", as_index=False)
        .size()
        .rename(columns={"size": "customer_count"})
        .sort_values("customer_segment", kind="stable")
        .reset_index(drop=True)
    )


def _require_columns(
    dataframe: pd.DataFrame,
    columns: tuple[str, ...],
    dataset_name: str,
) -> None:
    missing_columns = [
        column for column in columns if column not in dataframe.columns
    ]
    if missing_columns:
        raise ValueError(
            f"{dataset_name} data is missing columns: "
            + ", ".join(missing_columns)
        )
