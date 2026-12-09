// Objective: Calculate each supplier's share of the supplier-product association count.
MATCH (s:Supplier)-[:SUPPLIES]->(p:Product)

WITH
    s,
    count(DISTINCT p) AS supplied_products

WITH
    collect({
        supplier_id: s.supplier_id,
        supplied_products: supplied_products
    }) AS supplier_data,
    sum(supplied_products) AS total_supplier_product_associations

UNWIND supplier_data AS supplier

RETURN
    supplier.supplier_id AS supplier_id,
    supplier.supplied_products AS supplied_products,
    total_supplier_product_associations,
    round(
        supplier.supplied_products * 10000.0 /
        total_supplier_product_associations
    ) / 100.0 AS supplier_share_percentage

ORDER BY supplier_share_percentage DESC;