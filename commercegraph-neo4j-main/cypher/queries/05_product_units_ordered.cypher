/*
 * PROJECT: CommerceGraph
 * QUERY: Product Units Ordered
 * CATEGORY: Business Analysis
 *
 * PURPOSE:
 * Sum the quantity recorded for each product across orders.
 *
 * OUTPUT GRAIN:
 * One row per product connected to at least one order through CONTAINS.
 *
 * ENTITIES:
 * Order, Product.
 *
 * RELATIONSHIPS:
 * Order-[:CONTAINS]->Product, using the quantity relationship property.
 *
 * INTERPRETATION:
 * total_units is the sum of ordered quantities, not the number of orders or
 * distinct products.
 *
 * NOTES:
 * Includes all order statuses, including cancelled orders. Apply an explicit
 * status rule if the intended metric is completed sales rather than quantities
 * ordered. Products without a CONTAINS relationship are not returned.
 */

MATCH (order:Order)-[contains:CONTAINS]->(product:Product)
WITH
    product,
    sum(contains.quantity) AS total_units
RETURN
    product.product_id AS product_id,
    product.name AS product,
    total_units
ORDER BY total_units DESC;
