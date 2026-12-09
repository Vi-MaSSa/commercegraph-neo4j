/*
 * PROJECT: CommerceGraph
 * QUERY: Orders Without Payment
 * CATEGORY: Data Quality
 *
 * PURPOSE:
 * Find orders without an outgoing HAS_PAYMENT relationship to a Payment node.
 *
 * OUTPUT GRAIN:
 * One row per order without a linked payment.
 *
 * ENTITIES:
 * Order, Payment.
 *
 * RELATIONSHIPS:
 * Order-[:HAS_PAYMENT]->Payment.
 *
 * INTERPRETATION:
 * Results are candidates for investigation; the expected payment lifecycle
 * may depend on business rules.
 *
 * NOTES:
 * Uses a negative relationship pattern and does not require Payment properties.
 */

MATCH (order:Order)
WHERE NOT (order)-[:HAS_PAYMENT]->(:Payment)
RETURN
    order.order_id AS order_id,
    order.status AS order_status
ORDER BY order_id;
