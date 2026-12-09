// Objective: Recommend products that frequently occur with each source product in delivered orders.
MATCH (p1:Product)

CALL (p1) {
    MATCH (o:Order {status: 'delivered'})-[:CONTAINS]->(p1)
    WITH p1, count(DISTINCT o) AS orders_with_p1

    MATCH (o:Order {status: 'delivered'})-[:CONTAINS]->(p1)
    MATCH (o)-[:CONTAINS]->(p2:Product)

    WHERE p1.product_id <> p2.product_id

    WITH
        p1,
        p2,
        orders_with_p1,
        count(DISTINCT o) AS orders_together

    WHERE orders_together >= 2

    CALL (p2) {
        MATCH (o:Order {status: 'delivered'})-[:CONTAINS]->(p2)
        RETURN count(DISTINCT o) AS orders_with_p2
    }

    CALL () {
        MATCH (o:Order {status: 'delivered'})
        RETURN count(o) AS total_delivered_orders
    }

    WITH
        p1,
        p2,
        orders_together,
        orders_with_p1,
        orders_with_p2,
        total_delivered_orders,

        orders_together * 1.0 / orders_with_p1 AS confidence,

        orders_together * 1.0 * total_delivered_orders /
            (orders_with_p1 * orders_with_p2) AS lift

    RETURN
        p2.product_id AS recommended_product,
        orders_together,
        round(confidence * 10000) / 100.0 AS confidence_percentage,
        round(lift * 100) / 100.0 AS lift

    ORDER BY lift DESC, orders_together DESC
    LIMIT 5
}

RETURN
    p1.product_id AS source_product,
    recommended_product,
    orders_together,
    confidence_percentage,
    lift

ORDER BY source_product, lift DESC;