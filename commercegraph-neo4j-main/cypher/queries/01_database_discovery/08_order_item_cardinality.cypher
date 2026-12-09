/*
 * PROJECT: CommerceGraph
 * QUERY: Order Item Cardinality
 * CATEGORY: Database Discovery
 *
 * PURPOSE:
 * Summarize order-item relationship counts, distinct products, and units.
 *
 * OUTPUT GRAIN:
 * One summary row across all orders.
 *
 * ENTITIES:
 * Order, Product.
 *
 * RELATIONSHIPS:
 * Order-[:CONTAINS]->Product, including relationship properties quantity
 * and unit_price.
 *
 * INTERPRETATION:
 * Relationship counts represent CONTAINS records, distinct_products counts
 * endpoint Product nodes, and total_units sums quantity. These metrics are
 * intentionally separate.
 *
 * NOTES:
 * OPTIONAL MATCH retains orders without items. A difference between
 * relationship counts and distinct products can indicate duplicate
 * Order-Product relationships and should be investigated.
 */

MATCH (order:Order)
OPTIONAL MATCH (order)-[item:CONTAINS]->(product:Product)
WITH
    order,
    count(item) AS order_item_relationships,
    count(DISTINCT product) AS distinct_products,
    coalesce(sum(item.quantity), 0) AS total_units
RETURN
    count(order) AS total_orders,
    min(order_item_relationships) AS min_order_item_relationships,
    max(order_item_relationships) AS max_order_item_relationships,
    round(avg(order_item_relationships) * 100) / 100.0
        AS avg_order_item_relationships,
    min(distinct_products) AS min_distinct_products,
    max(distinct_products) AS max_distinct_products,
    round(avg(distinct_products) * 100) / 100.0
        AS avg_distinct_products,
    min(total_units) AS min_units,
    max(total_units) AS max_units,
    round(avg(total_units) * 100) / 100.0 AS avg_units_per_order;
