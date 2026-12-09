// Objective: Measure each supplier's distinct-product coverage and share of the total catalog.
MATCH (s:Supplier)
OPTIONAL MATCH (s)-[:SUPPLIES]->(p:Product)

WITH
    s,
    count(DISTINCT p) AS supplied_products

CALL () {
    MATCH (product:Product)
    RETURN count(product) AS total_products
}

RETURN
    s.supplier_id AS supplier_id,
    supplied_products,
    total_products,
    round(
        supplied_products * 10000.0 / total_products
    ) / 100.0 AS catalog_coverage_percentage

ORDER BY supplied_products DESC;