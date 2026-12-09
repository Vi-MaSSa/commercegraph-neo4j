/*
 * PROJECT: CommerceGraph
 * QUERY: Order and Payment Status Crosscheck
 * CATEGORY: Data Quality
 *
 * PURPOSE:
 * Show observed combinations of Order.status and Payment.status.
 *
 * OUTPUT GRAIN:
 * One row per status combination among orders connected to payments.
 *
 * ENTITIES:
 * Order, Payment.
 *
 * RELATIONSHIPS:
 * Order-[:HAS_PAYMENT]->Payment.
 *
 * INTERPRETATION:
 * Review status combinations as observed data. This query does not classify
 * any combination as valid or invalid.
 *
 * NOTES:
 * Counts distinct orders and payments in each combination to avoid inflating
 * counts if duplicate HAS_PAYMENT relationships exist. Orders without
 * payments are not included.
 */

MATCH (order:Order)-[:HAS_PAYMENT]->(payment:Payment)
RETURN
    order.status AS order_status,
    payment.status AS payment_status,
    count(DISTINCT order) AS orders_in_combination,
    count(DISTINCT payment) AS payments_in_combination
ORDER BY order_status, payment_status;
