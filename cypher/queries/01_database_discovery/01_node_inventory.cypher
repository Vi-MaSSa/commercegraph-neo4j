/*
 * PROJECT: CommerceGraph
 * QUERY: Node Inventory
 * CATEGORY: Database Discovery
 *
 * PURPOSE:
 * Count nodes by label.
 *
 * OUTPUT GRAIN:
 * One row per node label.
 *
 * ENTITIES:
 * All node labels.
 *
 * RELATIONSHIPS:
 * None.
 *
 * INTERPRETATION:
 * Counts each node once for each label it has.
 *
 * NOTES:
 * Nodes with multiple labels contribute to each corresponding label count.
 * Unlabeled nodes are not returned by this query.
 */

MATCH (node)
UNWIND labels(node) AS label
RETURN
    label,
    count(*) AS total
ORDER BY total DESC;
