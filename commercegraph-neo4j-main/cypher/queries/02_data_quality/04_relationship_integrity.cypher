/*
 * PROJECT: CommerceGraph
 * QUERY: Orders With Multiple Payments
 * CATEGORY: Data Quality
 *
 * PURPOSE:
 * Identify orders connected to more than one distinct Payment node.
 *
 * OUTPUT GRAIN:
 * One row per order with multiple associated Payment nodes.
 *
 * ENTITIES:
 * Order, Payment.
 *
 * RELATIONSHIPS:
 * Order-[:HAS_PAYMENT]->Payment.
 *
 * INTERPRETATION:
 * Multiple payments are an investigation signal only; they are not
 * automatically classified as an error.
 *
 * NOTES:
 * Counts distinct Payment nodes, not relationship records.
 */

MATCH (order:Order)-[:HAS_PAYMENT]->(payment:Payment)
WITH
    order,
    count(DISTINCT payment) AS total_payments
WHERE total_payments > 1
RETURN
    order.order_id AS order_id,
    total_payments
ORDER BY total_payments DESC;
