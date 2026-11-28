/*
 * PROJECT: CommerceGraph
 * QUERY: Total Node Count
 * CATEGORY: Database Discovery
 *
 * PURPOSE:
 * Return the exact number of nodes in the database, independent of labels.
 *
 * OUTPUT GRAIN:
 * One row containing the total node count.
 *
 * ENTITIES:
 * All nodes.
 *
 * RELATIONSHIPS:
 * None.
 *
 * INTERPRETATION:
 * Each database node is counted once, including unlabeled nodes.
 */

MATCH (node)
RETURN count(node) AS total_nodes;
