// Objective: Segment customers by order activity and delivered-order value.
MATCH (c:Customer)
OPTIONAL MATCH (c)-[:PLACED]->(o:Order)

WITH
    c,
    count(o) AS total_orders,
    sum(CASE WHEN o.status = 'delivered' THEN 1 ELSE 0 END) AS delivered_orders,
    sum(CASE WHEN o.status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_orders

OPTIONAL MATCH (c)-[:PLACED]->(delivered:Order {status: 'delivered'})
OPTIONAL MATCH (delivered)-[item:CONTAINS]->(:Product)

WITH
    c,
    total_orders,
    delivered_orders,
    cancelled_orders,
    sum(
        coalesce(item.quantity, 0) *
        coalesce(item.unit_price, 0.0)
    ) AS delivered_value

RETURN
    c.customer_id AS customer_id,
    total_orders,
    delivered_orders,
    cancelled_orders,
    round(delivered_value * 100) / 100.0 AS delivered_value,

    CASE
        WHEN total_orders = 0 THEN 'NO_ORDERS'
        WHEN delivered_orders = 0 THEN 'NO_DELIVERED_ORDERS'
        WHEN delivered_value >= 10000 THEN 'HIGH_VALUE'
        WHEN delivered_value >= 5000 THEN 'MEDIUM_VALUE'
        ELSE 'LOW_VALUE'
    END AS customer_segment

ORDER BY delivered_value DESC;