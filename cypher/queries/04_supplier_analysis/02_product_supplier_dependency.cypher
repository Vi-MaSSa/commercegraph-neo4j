// Objective: Identify how many suppliers provide each product and classify supplier dependency.
MATCH (p:Product)
OPTIONAL MATCH (s:Supplier)-[:SUPPLIES]->(p)

WITH
    p,
    count(DISTINCT s) AS supplier_count,
    collect(DISTINCT s.supplier_id) AS suppliers

RETURN
    p.product_id AS product_id,
    supplier_count,
    suppliers,

    CASE
        WHEN supplier_count = 0 THEN 'NO_SUPPLIER'
        WHEN supplier_count = 1 THEN 'SINGLE_SUPPLIER'
        ELSE 'MULTIPLE_SUPPLIERS'
    END AS dependency_status

ORDER BY supplier_count ASC, product_id;