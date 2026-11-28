// Objective: Return valid product identifiers and display names for recommendation validation.
MATCH (product:Product)
RETURN
    product.product_id AS product_id,
    product.name AS product_name
ORDER BY product_id;
