/*
 * PROJECT: CommerceGraph
 * QUERY: Missing Expected Relationships
 * CATEGORY: Data Quality
 *
 * PURPOSE:
 * Return customers, orders, or products missing selected model relationships.
 *
 * OUTPUT GRAIN:
 * One row per matching node for the selected check.
 *
 * ENTITIES:
 * Customer, Order, Product, Supplier.
 *
 * RELATIONSHIPS:
 * Customer-[:PLACED]->Order,
 * Order-[:CONTAINS]->Product,
 * Supplier-[:SUPPLIES]->Product.
 *
 * INTERPRETATION:
 * Review each result against the project's business rules and data lifecycle.
 * A match is an investigation candidate, not an automatic data error.
 *
 * NOTES:
 * Run each independent query below separately in Neo4j Browser.
 */

// Customers without orders
MATCH (customer:Customer)
WHERE NOT (customer)-[:PLACED]->(:Order)
RETURN customer;

// Orders without customers
MATCH (order:Order)
WHERE NOT (:Customer)-[:PLACED]->(order)
RETURN order;

// Orders without products
MATCH (order:Order)
WHERE NOT (order)-[:CONTAINS]->(:Product)
RETURN order;

// Products without suppliers
MATCH (product:Product)
WHERE NOT (:Supplier)-[:SUPPLIES]->(product)
RETURN product;
