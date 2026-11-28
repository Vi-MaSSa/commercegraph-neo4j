/*
 * PROJECT: CommerceGraph
 * QUERY: Property Inspection
 * CATEGORY: Database Discovery
 *
 * PURPOSE:
 * Sample node labels, property keys, and node values for schema exploration.
 *
 * OUTPUT GRAIN:
 * One row per sampled node.
 *
 * ENTITIES:
 * All node labels.
 *
 * RELATIONSHIPS:
 * None.
 *
 * INTERPRETATION:
 * Use the returned nodes and keys to inspect the properties currently stored.
 *
 * NOTES:
 * The sample is limited to 20 nodes and has no ordering guarantee; it is not
 * an exhaustive inventory of property values or property presence.
 */

MATCH (node)
RETURN
    labels(node) AS entity,
    keys(node) AS properties,
    node
LIMIT 20;
