"""Shared query and CSV contracts for Product Recommendation."""

PRODUCT_RECOMMENDATION_HISTORY_QUERY = (
    "05_product_recommendations/02_customer_product_history.cypher"
)
PRODUCT_RECOMMENDATION_CATALOG_QUERY = (
    "05_product_recommendations/03_product_catalog.cypher"
)

PRODUCT_RECOMMENDATIONS_CSV = "product_recommendations.csv"
PRODUCT_RECOMMENDATION_HISTORY_CSV = "product_recommendation_history.csv"
PRODUCT_RECOMMENDATION_METADATA_CSV = "product_recommendation_metadata.csv"

PRODUCT_RECOMMENDATION_HISTORY_COLUMNS = (
    "customer_id",
    "product_id",
    "product_name",
    "delivered_orders_with_product",
)
PRODUCT_RECOMMENDATION_COLUMNS = (
    "customer_id",
    "recommended_product_id",
    "recommended_product_name",
    "recommendation_score",
    "source_product_id",
    "source_product_name",
    "co_occurrence",
    "support",
    "confidence",
    "lift",
    "recommendation_rank",
    "recommendation_reason",
    "supporting_cooccurrence",
    "supporting_source_count",
    "supporting_source_product_ids",
    "max_association_score",
    "mean_association_score",
)
PRODUCT_RECOMMENDATION_METADATA_COLUMNS = (
    "requested_top_n",
    "min_cooccurrence",
    "confidence_weight",
    "lift_weight",
    "cooccurrence_weight",
    "lift_cap",
    "cooccurrence_cap",
    "max_association_weight",
    "mean_association_weight",
    "customer_count",
    "customers_with_history",
    "recommendation_count",
)
