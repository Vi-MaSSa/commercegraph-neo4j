/*
 * PROJECT: CommerceGraph
 * QUERY: Duplicate Order-Product Relationships
 * CATEGORY: Data Quality
 *
 * PURPOSE:
 * Find order-product pairs connected by more than one CONTAINS relationship.
 *
 * OUTPUT GRAIN:
 * One row per Order-Product node pair with multiple relationships.
 *
 * ENTITIES:
 * Order, Product.
 *
 * RELATIONSHIPS:
 * Order-[:CONTAINS]->Product.
 *
 * INTERPRETATION:
 * Each result identifies multiple relationship records for the same pair.
 * Review before deciding whether this is invalid for the data model.
 *
 * NOTES:
 * Counts relationship records, not units or distinct products. The importer
 * uses MERGE for this pair, but existing data still requires validation.
 */

MATCH (order:Order)-[item:CONTAINS]->(product:Product)
WITH
    order,
    product,
    count(item) AS relationship_count
WHERE relationship_count > 1
RETURN
    order.order_id AS order_id,
    product.product_id AS product_id,
    relationship_count
ORDER BY relationship_count DESC, order_id, product_id;
