// Objective: Return each customer's distinct delivered-order product history, including customers with no delivered purchases.
MATCH (customer:Customer)
CALL (customer) {
    OPTIONAL MATCH
        (customer)-[:PLACED]->(delivered_order:Order {status: 'delivered'})
        -[:CONTAINS]->(product:Product)
    WITH
        product,
        count(DISTINCT delivered_order) AS delivered_orders_with_product
    RETURN
        product.product_id AS product_id,
        product.name AS product_name,
        delivered_orders_with_product
}
RETURN
    customer.customer_id AS customer_id,
    product_id,
    product_name,
    delivered_orders_with_product
ORDER BY customer_id, product_id;
