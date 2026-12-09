"""Generate a dataset fingerprint from delivered Neo4j order-product pairs."""

from commercegraph.database.neo4j_client import Neo4jClient
from shared.integrity.dataset_fingerprint import generate_fingerprint

DELIVERED_ORDER_PRODUCT_PAIRS_QUERY = """
MATCH (o:Order {status: 'delivered'})-[:CONTAINS]->(p:Product)
RETURN DISTINCT o.order_id AS order_id, p.product_id AS product_id
ORDER BY order_id, product_id
"""


def fingerprint_delivered_order_product_pairs(client: Neo4jClient) -> str:
    """Read distinct delivered order-product pairs and fingerprint their IDs."""
    records = client.execute_read(DELIVERED_ORDER_PRODUCT_PAIRS_QUERY)
    pairs = [
        (record["order_id"], record["product_id"])
        for record in records
    ]
    return generate_fingerprint(pairs)
