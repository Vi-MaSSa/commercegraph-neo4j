"""Tests for fingerprinting order-product pairs read from Neo4j."""

import sys
from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parents[1] / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.integrity.neo4j_fingerprint import (  # noqa: E402
    fingerprint_delivered_order_product_pairs,
)
from shared.integrity.dataset_fingerprint import generate_fingerprint  # noqa: E402


class StubNeo4jClient:
    def __init__(self, records: list[dict[str, str]]) -> None:
        self.records = records
        self.query: str | None = None

    def execute_read(self, query: str) -> list[dict[str, str]]:
        self.query = query
        return self.records


def test_fingerprint_uses_only_distinct_delivered_order_product_ids() -> None:
    records = [
        {"order_id": "ORD002", "product_id": "PRD001"},
        {"order_id": "ORD001", "product_id": "PRD002"},
        {"order_id": "ORD001", "product_id": "PRD001"},
        {"order_id": "ORD001", "product_id": "PRD001"},
    ]
    client = StubNeo4jClient(records)

    result = fingerprint_delivered_order_product_pairs(client)

    assert result == generate_fingerprint(
        [
            ("ORD002", "PRD001"),
            ("ORD001", "PRD002"),
            ("ORD001", "PRD001"),
            ("ORD001", "PRD001"),
        ]
    )
    assert client.query is not None
    assert "status: 'delivered'" in client.query
    assert "RETURN DISTINCT" in client.query
    assert "o.order_id AS order_id" in client.query
    assert "p.product_id AS product_id" in client.query
    assert "quantity" not in client.query
    assert "unit_price" not in client.query
