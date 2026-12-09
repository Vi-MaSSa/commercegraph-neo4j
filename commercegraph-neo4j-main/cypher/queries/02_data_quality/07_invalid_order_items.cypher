/*
 * PROJECT: CommerceGraph
 * QUERY: Invalid Order Items
 * CATEGORY: Data Quality
 *
 * PURPOSE:
 * Identify CONTAINS relationships with missing or out-of-range item properties.
 *
 * OUTPUT GRAIN:
 * One row per Order-Product relationship matching a check.
 *
 * ENTITIES:
 * Order, Product.
 *
 * RELATIONSHIPS:
 * Order-[:CONTAINS]->Product, with quantity and unit_price properties.
 *
 * INTERPRETATION:
 * Missing quantity, non-positive quantity, missing unit_price, or negative
 * unit_price are review candidates under the assumptions documented here.
 *
 * NOTES:
 * Zero unit_price is allowed. Confirm these validation rules against the
 * business policy before treating any returned row as invalid.
 */

MATCH (order:Order)-[item:CONTAINS]->(product:Product)
WHERE
    item.quantity IS NULL
    OR item.quantity <= 0
    OR item.unit_price IS NULL
    OR item.unit_price < 0
RETURN
    order.order_id AS order_id,
    product.product_id AS product_id,
    item.quantity AS quantity,
    item.unit_price AS unit_price
ORDER BY order_id, product_id;
