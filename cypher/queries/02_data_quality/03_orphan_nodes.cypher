/*
 * PROJECT: CommerceGraph
 * QUERY: Nodes Without Relationships
 * CATEGORY: Data Quality
 *
 * PURPOSE:
 * Find nodes that have no incoming or outgoing relationships.
 *
 * OUTPUT GRAIN:
 * One row per node with zero relationships.
 *
 * ENTITIES:
 * All node labels.
 *
 * RELATIONSHIPS:
 * All relationship types and directions.
 *
 * INTERPRETATION:
 * Treat results as candidates for review, not as inherently invalid nodes.
 * Whether an isolated node is unexpected depends on the entity's lifecycle
 * and the business rules applied to the graph.
 *
 * NOTES:
 * This is a broad structural check; it does not determine whether an isolated
 * node is valid for a particular label.
 */

MATCH (node)
OPTIONAL MATCH (node)-[relationship]-()
WITH node, count(relationship) AS total_relationships
WHERE total_relationships = 0
RETURN
    labels(node) AS entity,
    total_relationships,
    node;
