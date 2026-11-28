// Objective: Compute the supplier concentration HHI and classify the concentration level.
MATCH (s:Supplier)-[:SUPPLIES]->(p:Product)

WITH
    s,
    count(DISTINCT p) AS supplied_products

WITH
    collect({
        supplier_id: s.supplier_id,
        supplied_products: supplied_products
    }) AS supplier_data,
    sum(supplied_products) AS total_associations

WITH
    supplier_data,
    total_associations,
    reduce(
        hhi = 0.0,
        supplier IN supplier_data |
            hhi +
            (
                supplier.supplied_products * 100.0 /
                total_associations
            ) *
            (
                supplier.supplied_products * 100.0 /
                total_associations
            )
    ) AS hhi

RETURN
    total_associations,
    size(supplier_data) AS total_suppliers,
    round(hhi * 100) / 100.0 AS hhi_index,
    CASE
        WHEN hhi < 1500 THEN 'LOW_CONCENTRATION'
        WHEN hhi < 2500 THEN 'MODERATE_CONCENTRATION'
        ELSE 'HIGH_CONCENTRATION'
    END AS concentration_level;