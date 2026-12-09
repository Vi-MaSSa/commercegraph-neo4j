"""Tests that the recommendation batch enforces Product Affinity integrity."""

import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
SCRIPTS_ROOT = PROJECT_ROOT / "scripts"
for import_root in (SOURCE_ROOT, SCRIPTS_ROOT):
    if str(import_root) not in sys.path:
        sys.path.insert(0, str(import_root))

import run_product_recommendations as recommendation_runner  # noqa: E402
from commercegraph.analytics.product_affinity_schema import (  # noqa: E402
    PRODUCT_AFFINITY_COLUMNS,
    PRODUCT_AFFINITY_METRICS_CSV,
    PRODUCT_AFFINITY_SUMMARY_CSV,
)
from commercegraph.analytics.product_recommendation_schema import (  # noqa: E402
    PRODUCT_RECOMMENDATION_HISTORY_COLUMNS,
)
from commercegraph.integrity.neo4j_fingerprint import FingerprintSnapshot  # noqa: E402
from commercegraph.integrity.product_affinity_metadata import (  # noqa: E402
    PRODUCT_AFFINITY_METADATA_FILENAME,
    create_product_affinity_metadata,
    write_product_affinity_metadata,
)
from shared.integrity.dataset_fingerprint import generate_fingerprint  # noqa: E402


class StubNeo4jClient:
    def __init__(self, _config: object) -> None:
        self.records = [
            {"order_id": "ORD1", "product_id": "A"},
            {"order_id": "ORD1", "product_id": "B"},
            {"order_id": "ORD2", "product_id": "A"},
            {"order_id": "ORD2", "product_id": "B"},
        ]

    def __enter__(self) -> "StubNeo4jClient":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def verify_connectivity(self) -> None:
        return None

    def execute_read(self, _query: str) -> list[dict[str, str]]:
        return self.records


class StubAnalyticsService:
    def __init__(self, _client: StubNeo4jClient) -> None:
        self.queries: list[str] = []

    def execute(self, query: str) -> pd.DataFrame:
        self.queries.append(str(query))
        if query == recommendation_runner.PRODUCT_AFFINITY_SUMMARY_QUERY:
            return pd.DataFrame({"total_delivered_orders": [10]})
        if query == recommendation_runner.PRODUCT_RECOMMENDATION_HISTORY_QUERY:
            return pd.DataFrame(
                [
                    {
                        "customer_id": "CUS1",
                        "product_id": "A",
                        "product_name": "Product A",
                        "delivered_orders_with_product": 2,
                    }
                ],
                columns=PRODUCT_RECOMMENDATION_HISTORY_COLUMNS,
            )
        return pd.DataFrame(
            [
                {"product_id": "A", "product_name": "Product A"},
                {"product_id": "B", "product_name": "Product B"},
            ]
        )


def _prepare_affinity_artifacts(
    root: Path,
    metadata_fingerprint: str | None = None,
) -> None:
    analytics_dir = root / "data" / "analytics"
    analytics_dir.mkdir(parents=True, exist_ok=True)
    affinity_fingerprint = metadata_fingerprint or generate_fingerprint(
        [
            ("ORD1", "A"),
            ("ORD1", "B"),
            ("ORD2", "A"),
            ("ORD2", "B"),
        ]
    )
    affinity_metrics = pd.DataFrame(
        [
            {
                "product_1": "A",
                "product_2": "B",
                "orders_with_product_1": 2,
                "orders_with_product_2": 2,
                "orders_containing_both": 2,
                "total_delivered_orders": 10,
                "support": 0.2,
                "confidence_1_to_2": 1.0,
                "confidence_2_to_1": 1.0,
                "lift": 5.0,
            }
        ],
        columns=PRODUCT_AFFINITY_COLUMNS,
    )
    affinity_metrics.to_csv(
        analytics_dir / PRODUCT_AFFINITY_METRICS_CSV,
        index=False,
    )
    pd.DataFrame({"total_delivered_orders": [10]}).to_csv(
        analytics_dir / PRODUCT_AFFINITY_SUMMARY_CSV,
        index=False,
    )
    snapshot_pairs = [
        ("ORD1", "A"),
        ("ORD1", "B"),
        ("ORD2", "A"),
        ("ORD2", "B"),
    ]
    snapshot = FingerprintSnapshot(
        affinity_fingerprint,
        len(snapshot_pairs),
    )
    if metadata_fingerprint is not None:
        snapshot = FingerprintSnapshot(metadata_fingerprint, len(snapshot_pairs))
    metadata = create_product_affinity_metadata(snapshot)
    write_product_affinity_metadata(
        analytics_dir / PRODUCT_AFFINITY_METADATA_FILENAME,
        metadata,
    )


def _patch_runner(
    monkeypatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(recommendation_runner, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(
        recommendation_runner.Neo4jConfig,
        "from_env",
        lambda: object(),
    )
    monkeypatch.setattr(
        recommendation_runner,
        "Neo4jClient",
        StubNeo4jClient,
    )
    monkeypatch.setattr(
        recommendation_runner,
        "AnalyticsService",
        StubAnalyticsService,
    )


def test_recommendation_run_is_blocked_on_affinity_fingerprint_mismatch(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _prepare_affinity_artifacts(
        tmp_path,
        metadata_fingerprint=generate_fingerprint([("ORDX", "A")]),
    )
    _patch_runner(monkeypatch, tmp_path)

    result = recommendation_runner.main()

    assert result == 1
    assert not (
        tmp_path
        / "data"
        / "analytics"
        / recommendation_runner.PRODUCT_RECOMMENDATIONS_CSV
    ).exists()


def test_recommendation_run_proceeds_with_valid_affinity_metadata(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _prepare_affinity_artifacts(tmp_path)
    _patch_runner(monkeypatch, tmp_path)

    result = recommendation_runner.main()

    assert result == 0
    recommendations_path = (
        tmp_path
        / "data"
        / "analytics"
        / recommendation_runner.PRODUCT_RECOMMENDATIONS_CSV
    )
    assert recommendations_path.is_file()
    recommendations = pd.read_csv(recommendations_path)
    assert recommendations["recommended_product_id"].tolist() == ["B"]


def test_recommendation_run_is_blocked_when_affinity_artifacts_are_missing(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _patch_runner(monkeypatch, tmp_path)

    result = recommendation_runner.main()

    assert result == 1


def test_recommendation_run_is_blocked_when_affinity_metadata_is_missing(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _prepare_affinity_artifacts(tmp_path)
    (
        tmp_path
        / "data"
        / "analytics"
        / PRODUCT_AFFINITY_METADATA_FILENAME
    ).unlink()
    _patch_runner(monkeypatch, tmp_path)

    result = recommendation_runner.main()

    assert result == 1
    assert not (
        tmp_path
        / "data"
        / "analytics"
        / recommendation_runner.PRODUCT_RECOMMENDATIONS_CSV
    ).exists()
