"""Generate a dataset fingerprint from delivered Neo4j order-product pairs."""

from dataclasses import dataclass

from commercegraph.database.neo4j_client import Neo4jClient
from shared.integrity.dataset_fingerprint import (
    canonicalize_pairs,
    generate_fingerprint,
)

DELIVERED_ORDER_PRODUCT_PAIRS_QUERY = """
MATCH (o:Order {status: 'delivered'})-[:CONTAINS]->(p:Product)
RETURN DISTINCT o.order_id AS order_id, p.product_id AS product_id
ORDER BY order_id, product_id
"""


@dataclass(frozen=True)
class FingerprintSnapshot:
    """Fingerprint and canonical pair count from one Neo4j query result."""

    fingerprint: str
    pair_count: int


def read_delivered_order_product_fingerprint(
    client: Neo4jClient,
) -> FingerprintSnapshot:
    """Read delivered pairs once and return their fingerprint and count."""
    records = client.execute_read(DELIVERED_ORDER_PRODUCT_PAIRS_QUERY)
    pairs = [
        (record["order_id"], record["product_id"])
        for record in records
    ]
    canonical_pairs = canonicalize_pairs(pairs)
    return FingerprintSnapshot(
        fingerprint=generate_fingerprint(canonical_pairs),
        pair_count=len(canonical_pairs),
    )


def fingerprint_delivered_order_product_pairs(client: Neo4jClient) -> str:
    """Read distinct delivered order-product pairs and fingerprint their IDs."""
    return read_delivered_order_product_fingerprint(client).fingerprint