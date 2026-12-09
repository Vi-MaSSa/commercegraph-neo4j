# Database Discovery and Data Quality Queries

The reusable Cypher queries in `cypher/queries/` support graph discovery and
investigative data-quality checks. They complement the existing schema,
validation, and business-analysis files without replacing them.

## Organization

```text
cypher/
├── 01_constraints.cypher
├── 02_schema_counts.cypher
├── 03_validation.cypher
└── queries/
    ├── 01_database_discovery/
    │   ├── 01_node_inventory.cypher
    │   ├── 02_relationship_inventory.cypher
    │   ├── 03_property_inspection.cypher
    │   ├── 04_schema_constraints.cypher
    │   ├── 05_order_product_cardinality.cypher
    │   ├── 06_order_status_distribution.cypher
    │   ├── 07_payment_status_distribution.cypher
    │   └── 08_order_item_cardinality.cypher
    ├── 02_data_quality/
    │   ├── 01_missing_properties.cypher
    │   ├── 02_missing_relationships.cypher
    │   ├── 03_orphan_nodes.cypher
    │   ├── 04_relationship_integrity.cypher
    │   ├── 05_order_payment_status_crosscheck.cypher
    │   ├── 06_orders_without_payment.cypher
    │   ├── 07_invalid_order_items.cypher
    │   └── 08_duplicate_order_product_relationships.cypher
    ├── 01_customer_behavior.cypher
    ├── 02_product_affinity.cypher
    ├── 03_supplier_coverage.cypher
    ├── 04_customer_recommendations.cypher
    └── 05_product_units_ordered.cypher
```

`01_database_discovery/` contains read-only inventory, sample inspection,
constraint listing, status distributions, and order/order-item cardinality
queries. The status-distribution files were already present in this folder and
remain here to preserve the established layout.
`02_data_quality/` contains investigative checks for missing properties,
expected relationships, isolated nodes, and multiple payments per order.
The existing files in `cypher/` and the business-query files remain in place.
`05_product_units_ordered.cypher` sums the `quantity` relationship property
per product; it includes all order statuses, so cancelled orders are included.
Future categories can be added when their analyses are specified.

## Running queries in Neo4j Browser

1. Connect to the intended Neo4j Aura database in Neo4j Browser.
2. Open a `.cypher` file and paste its query into the Browser editor. The
   comment header explains its purpose, result grain, and caveats.
3. Execute the query and inspect the returned records. For
   `02_missing_relationships.cypher`, run each of its four query blocks
   separately.
4. Record the database/version and execution date when adding validation
   evidence; do not infer results from the query text.

All queries documented here are read-only. They do not create or alter nodes,
relationships, constraints, or other database objects.

## Query catalog

| File | Purpose | Result grain |
| --- | --- | --- |
| `01_database_discovery/01_node_inventory.cypher` | Count nodes by label. A node with multiple labels contributes to each label; unlabeled nodes are not returned. | One row per label |
| `01_database_discovery/02_relationship_inventory.cypher` | Count relationship patterns by origin labels, type, and destination labels. | One row per pattern |
| `01_database_discovery/03_property_inspection.cypher` | Sample nodes, labels, and property keys. | Up to 20 nodes |
| `01_database_discovery/04_schema_constraints.cypher` | List constraints in the current database. | One row per constraint |
| `01_database_discovery/05_order_product_cardinality.cypher` | Summarize minimum, maximum, and average distinct products per order. Orders without products are retained with a count of zero. | One summary row |
| `01_database_discovery/06_order_status_distribution.cypher` | Count orders by status and calculate their share of all orders. | One row per status |
| `01_database_discovery/07_payment_status_distribution.cypher` | Count payments by status and calculate their share of all payments. | One row per status |
| `01_database_discovery/08_order_item_cardinality.cypher` | Compare CONTAINS relationship counts, distinct products, and summed units per order. | One summary row |
| `02_data_quality/01_missing_properties.cypher` | Count missing known key properties for Order, Payment, Product, and Customer. | One row per entity-property pair |
| `02_data_quality/02_missing_relationships.cypher` | Return customers without orders, orders without customers or products, and products without suppliers. | One row per matching node in the selected check |
| `02_data_quality/03_orphan_nodes.cypher` | Find nodes with no incoming or outgoing relationships. An isolated node is not necessarily invalid. | One row per isolated node |
| `02_data_quality/04_relationship_integrity.cypher` | Find orders connected to multiple distinct payments. Treat these as investigation candidates, not automatic errors. | One row per matching order |
| `02_data_quality/05_order_payment_status_crosscheck.cypher` | Show observed combinations of order and payment statuses without classifying them. | One row per status combination |
| `02_data_quality/06_orders_without_payment.cypher` | Return orders without a linked Payment node. | One row per matching order |
| `02_data_quality/07_invalid_order_items.cypher` | Find CONTAINS relationships with missing or non-positive quantities or negative unit prices. | One row per matching relationship |
| `02_data_quality/08_duplicate_order_product_relationships.cypher` | Find order-product pairs with multiple CONTAINS relationships. | One row per matching pair |

## Execution and validation status

The queries created or corrected in this audit have **not** been run against
the Neo4j Aura instance. `05_order_product_cardinality.cypher` contains
comments recording a prior execution, but those values were not independently
verified during this audit. The newly added queries also require manual
execution and interpretation in Neo4j Browser; no results are claimed here.

The repository includes existing validation files and instructions, but the
repository alone does not provide evidence that any of them were executed
successfully. Mark queries as validated only after confirming execution in
the target database.

## Compatibility notes

The queries use standard Cypher constructs. `SHOW CONSTRAINTS` requires Neo4j
4.4 or later. Both order-cardinality queries use the one-argument `round()`
function and scale averages to two decimal places to avoid depending on a
multi-argument `round()` signature. If the target Aura version is older than
4.4, use its version-appropriate schema inspection command.
