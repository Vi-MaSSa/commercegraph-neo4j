/*
 * PROJECT: CommerceGraph
 * QUERY: Relationship Inventory
 * CATEGORY: Database Discovery
 *
 * PURPOSE:
 * Identify relationship patterns by origin label, type, and destination label.
 *
 * OUTPUT GRAIN:
 * One row per origin-relationship-destination pattern.
 *
 * ENTITIES:
 * All node labels.
 *
 * RELATIONSHIPS:
 * All relationship types and directions.
 *
 * INTERPRETATION:
 * relationship_count is the number of relationships in each pattern.
 *
 * NOTES:
 * This counts relationships, not distinct endpoint nodes. Label values are
 * returned as lists because a node may have more than one label.
 */

MATCH (origin_node)-[relationship]->(destination_node)
RETURN
    labels(origin_node) AS origin,
    type(relationship) AS relationship,
    labels(destination_node) AS destination,
    count(relationship) AS relationship_count
ORDER BY relationship_count DESC;
