// Objective: Measure support and co-purchase frequency for pairs of products in delivered orders.
MATCH (o:Order {status: 'delivered'})-[:CONTAINS]->(p1:Product)
MATCH (o)-[:CONTAINS]->(p2:Product)

WHERE p1.product_id < p2.product_id

WITH
    p1,
    p2,
    count(DISTINCT o) AS orders_together

CALL {
    MATCH (o:Order {status: 'delivered'})
    RETURN count(o) AS total_delivered_orders
}

RETURN
    p1.product_id AS product_1,
    p2.product_id AS product_2,
    orders_together,
    total_delivered_orders,
    round(
        orders_together * 10000.0 / total_delivered_orders
    ) / 100.0 AS support_percentage

ORDER BY orders_together DESC
LIMIT 20;