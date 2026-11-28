// Objective: Calculate complete, directional affinity metrics for distinct product pairs in delivered orders.
CALL () {
    MATCH (delivered_order:Order {status: 'delivered'})
    RETURN count(delivered_order) AS total_delivered_orders
}

MATCH (o:Order {status: 'delivered'})
OPTIONAL MATCH (o)-[:CONTAINS]->(p:Product)
WITH
    total_delivered_orders,
    o,
    collect(DISTINCT p.product_id) AS product_ids
UNWIND product_ids AS product_1
UNWIND product_ids AS product_2
WITH total_delivered_orders, o, product_1, product_2
WHERE product_1 < product_2
WITH
    total_delivered_orders,
    product_1,
    product_2,
    count(DISTINCT o) AS orders_containing_both

CALL (product_1) {
    MATCH (o:Order {status: 'delivered'})-[:CONTAINS]->(p:Product)
    WHERE p.product_id = product_1
    RETURN count(DISTINCT o) AS orders_with_product_1
}

CALL (product_2) {
    MATCH (o:Order {status: 'delivered'})-[:CONTAINS]->(p:Product)
    WHERE p.product_id = product_2
    RETURN count(DISTINCT o) AS orders_with_product_2
}

WITH
    product_1,
    product_2,
    orders_with_product_1,
    orders_with_product_2,
    orders_containing_both,
    total_delivered_orders,
    orders_containing_both * 1.0 / total_delivered_orders AS support,
    orders_containing_both * 1.0 / orders_with_product_1
        AS confidence_1_to_2,
    orders_containing_both * 1.0 / orders_with_product_2
        AS confidence_2_to_1,
    orders_containing_both * 1.0 * total_delivered_orders /
        (orders_with_product_1 * orders_with_product_2) AS lift

RETURN
    product_1,
    product_2,
    orders_with_product_1,
    orders_with_product_2,
    orders_containing_both,
    total_delivered_orders,
    support,
    confidence_1_to_2,
    confidence_2_to_1,
    lift

ORDER BY
    orders_containing_both DESC,
    lift DESC,
    product_1,
    product_2;