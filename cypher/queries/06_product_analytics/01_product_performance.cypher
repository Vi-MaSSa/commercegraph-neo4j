// Objective: Compare delivered-order demand, units sold, and transaction value
// by product, including average effective sale price.
MATCH (p:Product)
OPTIONAL MATCH (o:Order {status: 'delivered'})-[item:CONTAINS]->(p)

WITH
    p,
    count(DISTINCT o) AS delivered_orders,
    sum(coalesce(item.quantity, 0)) AS units_sold,
    sum(
        coalesce(item.quantity, 0) *
        coalesce(item.unit_price, 0.0)
    ) AS delivered_order_value

RETURN
    p.product_id AS product_id,
    p.price AS current_product_price,
    delivered_orders,
    units_sold,
    round(delivered_order_value * 100) / 100.0
        AS delivered_order_value,

    CASE
        WHEN units_sold = 0 THEN 0.0
        ELSE round(delivered_order_value * 100.0 / units_sold) / 100.0
    END AS average_unit_sale_price

ORDER BY delivered_order_value DESC