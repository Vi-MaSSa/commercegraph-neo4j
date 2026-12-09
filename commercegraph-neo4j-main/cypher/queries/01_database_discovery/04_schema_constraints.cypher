/*
 * PROJECT: CommerceGraph
 * QUERY: Schema Constraints
 * CATEGORY: Database Discovery
 *
 * PURPOSE:
 * List constraints defined in the current database.
 *
 * OUTPUT GRAIN:
 * One row per constraint.
 *
 * ENTITIES:
 * All constrained node labels or relationship types.
 *
 * RELATIONSHIPS:
 * Any relationship types referenced by existing constraints.
 *
 * INTERPRETATION:
 * Review the returned constraint definitions and their enforcement state.
 *
 * NOTES:
 * SHOW CONSTRAINTS is supported by Neo4j 4.4 and later. This query does not
 * create, alter, or remove schema objects.
 */

SHOW CONSTRAINTS;
