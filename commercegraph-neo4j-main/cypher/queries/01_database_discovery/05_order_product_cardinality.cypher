/*
 * PROJECT: CommerceGraph
 * QUERY: Order Product Cardinality
 * CATEGORY: Database Discovery
 *
 * PURPOSE:
 * Summarize the distribution of distinct products associated with each order.
 *
 * OUTPUT GRAIN:
 * One summary row across all orders.
 *
 * ENTITIES:
 * Order, Product.
 *
 * RELATIONSHIPS:
 * Order-[:CONTAINS]->Product.
 *
 * INTERPRETATION:
 * The minimum, maximum, and average describe distinct products per order,
 * not units sold.
 *
 * NOTES:
 * OPTIONAL MATCH retains orders without CONTAINS relationships as zero-product
 * orders. The result comments below record a prior execution and are not
 * independently verified in this audit.
 */

// Prior execution notes; retained from the existing file.
// Status: Executed successfully.
// Total orders: 400.
// Minimum distinct products: 1.
// Maximum: 4.
// Average: 2.47.

MATCH (order:Order)
OPTIONAL MATCH (order)-[:CONTAINS]->(product:Product)
WITH
    order,
    count(DISTINCT product) AS total_products
RETURN
    count(order) AS total_orders,
    min(total_products) AS min_products,
    max(total_products) AS max_products,
    round(avg(total_products) * 100) / 100.0 AS avg_products_per_order;
