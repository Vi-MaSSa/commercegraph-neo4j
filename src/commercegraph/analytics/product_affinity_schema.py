"""Shared CSV schema for Product Affinity analytics."""

PRODUCT_AFFINITY_METRICS_QUERY = (
    "03_customer_behavior/04_product_affinity_metrics.cypher"
)
PRODUCT_AFFINITY_SUMMARY_QUERY = (
    "03_customer_behavior/05_product_affinity_summary.cypher"
)
PRODUCT_AFFINITY_METRICS_CSV = "product_affinity_metrics.csv"
PRODUCT_AFFINITY_SUMMARY_CSV = "product_affinity_summary.csv"

PRODUCT_AFFINITY_ID_COLUMNS = ("product_1", "product_2")
PRODUCT_AFFINITY_COUNT_COLUMNS = (
    "orders_with_product_1",
    "orders_with_product_2",
    "orders_containing_both",
    "total_delivered_orders",
)
PRODUCT_AFFINITY_VALUE_COLUMNS = (
    "support",
    "confidence_1_to_2",
    "confidence_2_to_1",
    "lift",
)
PRODUCT_AFFINITY_COLUMNS = (
    *PRODUCT_AFFINITY_ID_COLUMNS,
    *PRODUCT_AFFINITY_COUNT_COLUMNS,
    *PRODUCT_AFFINITY_VALUE_COLUMNS,
)
PRODUCT_AFFINITY_SUMMARY_COLUMNS = ("total_delivered_orders",)
