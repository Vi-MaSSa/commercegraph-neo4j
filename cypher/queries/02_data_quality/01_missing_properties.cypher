/*
 * PROJECT: CommerceGraph
 * QUERY: Missing Required Properties
 * CATEGORY: Data Quality
 *
 * PURPOSE:
 * Count missing values for the known key properties of core entities.
 *
 * OUTPUT GRAIN:
 * One row per entity-property pair.
 *
 * ENTITIES:
 * Order, Payment, Product, Customer.
 *
 * RELATIONSHIPS:
 * None.
 *
 * INTERPRETATION:
 * missing_count is the number of nodes of that entity without the property.
 * Review the results against application requirements; this query does not
 * assert that every listed property is enforced as a database constraint.
 *
 * NOTES:
 * The property list is limited to properties documented for this model.
 */

MATCH (order:Order)
RETURN
    'Order' AS entity,
    'order_id' AS property,
    count(order) AS total_nodes,
    count(order) - count(order.order_id) AS missing_count
UNION ALL
MATCH (order:Order)
RETURN
    'Order' AS entity,
    'customer_id' AS property,
    count(order) AS total_nodes,
    count(order) - count(order.customer_id) AS missing_count
UNION ALL
MATCH (order:Order)
RETURN
    'Order' AS entity,
    'status' AS property,
    count(order) AS total_nodes,
    count(order) - count(order.status) AS missing_count
UNION ALL
MATCH (order:Order)
RETURN
    'Order' AS entity,
    'order_date' AS property,
    count(order) AS total_nodes,
    count(order) - count(order.order_date) AS missing_count
UNION ALL
MATCH (payment:Payment)
RETURN
    'Payment' AS entity,
    'payment_id' AS property,
    count(payment) AS total_nodes,
    count(payment) - count(payment.payment_id) AS missing_count
UNION ALL
MATCH (payment:Payment)
RETURN
    'Payment' AS entity,
    'order_id' AS property,
    count(payment) AS total_nodes,
    count(payment) - count(payment.order_id) AS missing_count
UNION ALL
MATCH (payment:Payment)
RETURN
    'Payment' AS entity,
    'method' AS property,
    count(payment) AS total_nodes,
    count(payment) - count(payment.method) AS missing_count
UNION ALL
MATCH (payment:Payment)
RETURN
    'Payment' AS entity,
    'status' AS property,
    count(payment) AS total_nodes,
    count(payment) - count(payment.status) AS missing_count
UNION ALL
MATCH (product:Product)
RETURN
    'Product' AS entity,
    'product_id' AS property,
    count(product) AS total_nodes,
    count(product) - count(product.product_id) AS missing_count
UNION ALL
MATCH (product:Product)
RETURN
    'Product' AS entity,
    'price' AS property,
    count(product) AS total_nodes,
    count(product) - count(product.price) AS missing_count
UNION ALL
MATCH (customer:Customer)
RETURN
    'Customer' AS entity,
    'customer_id' AS property,
    count(customer) AS total_nodes,
    count(customer) - count(customer.customer_id) AS missing_count
ORDER BY entity, property;
