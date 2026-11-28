/*
 * PROJECT: CommerceGraph
 * QUERY: Order Status Distribution
 * CATEGORY: Database Discovery
 *
 * PURPOSE:
 * Count orders by status and calculate each status share of all orders.
 *
 * OUTPUT GRAIN:
 * One row per Order.status value, including a null status group if present.
 *
 * ENTITIES:
 * Order.
 *
 * RELATIONSHIPS:
 * None.
 *
 * INTERPRETATION:
 * Percentages describe the observed status distribution; they do not
 * classify any status as a business error.
 *
 * NOTES:
 * Uses aggregation and collect/UNWIND rather than version-dependent
 * count-subquery or window-function syntax.
 */

MATCH (order:Order)
WITH
    order.status AS order_status,
    count(order) AS total_orders
WITH
    collect({
        status: order_status,
        total_orders: total_orders
    }) AS status_groups,
    sum(total_orders) AS grand_total
UNWIND status_groups AS status_group
RETURN
    status_group.status AS order_status,
    status_group.total_orders AS total_orders,
    round(status_group.total_orders * 10000.0 / grand_total) / 100.0
        AS percentage
ORDER BY total_orders DESC;