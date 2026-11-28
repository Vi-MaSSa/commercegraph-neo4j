// Objective: Analyze each customer's order count, units purchased, product lines, and delivered-order value.
MATCH (c:Customer)
OPTIONAL MATCH (c)-[:PLACED]->(o:Order)
OPTIONAL MATCH (o)-[item:CONTAINS]->(:Product)

WITH
    c,
    o,
    count(item) AS product_lines,
    sum(coalesce(item.quantity, 0)) AS total_units,
    sum(
        coalesce(item.quantity, 0) *
        coalesce(item.unit_price, 0.0)
    ) AS order_value

WITH
    c,
    count(o) AS total_orders,
    sum(total_units) AS total_units,
    sum(product_lines) AS total_product_lines,
    sum(order_value) AS gross_order_value,

    sum(
        CASE
            WHEN o.status = 'delivered'
            THEN order_value
            ELSE 0.0
        END
    ) AS delivered_order_value,

    sum(
        CASE
            WHEN o.status = 'delivered'
            THEN 1
            ELSE 0
        END
    ) AS delivered_orders,

    sum(
        CASE
            WHEN o.status = 'cancelled'
            THEN 1
            ELSE 0
        END
    ) AS cancelled_orders

RETURN
    c.customer_id AS customer_id,
    total_orders,
    total_units,
    total_product_lines,
    cancelled_orders,
    delivered_orders,
    round(gross_order_value * 100) / 100.0 AS gross_order_value,
    round(delivered_order_value * 100) / 100.0 AS delivered_order_value,

    CASE
        WHEN delivered_orders > 0
        THEN round(
            delivered_order_value * 100.0 /
            delivered_orders
        ) / 100.0
        ELSE 0.0
    END AS average_delivered_order_value

ORDER BY gross_order_value DESC;