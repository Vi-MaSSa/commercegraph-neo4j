"""Tests for Product Affinity extraction and metadata export orchestration."""

import json
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
SCRIPTS_ROOT = PROJECT_ROOT / "scripts"
for import_root in (SOURCE_ROOT, SCRIPTS_ROOT):
    if str(import_root) not in sys.path:
        sys.path.insert(0, str(import_root))

import run_product_affinity as affinity_runner  # noqa: E402
from commercegraph.analytics.product_affinity_schema import (  # noqa: E402
    PRODUCT_AFFINITY_COLUMNS,
    PRODUCT_AFFINITY_METRICS_CSV,
    PRODUCT_AFFINITY_SUMMARY_CSV,
)
from commercegraph.integrity.product_affinity_metadata import (  # noqa: E402
    PRODUCT_AFFINITY_METADATA_FILENAME,
)
from shared.integrity.dataset_fingerprint import generate_fingerprint  # noqa: E402


class StubNeo4jClient:
    def __init__(self, _config: object, snapshots: list[list[dict[str, str]]]):
        self.snapshots = snapshots
        self.read_count = 0

    def __enter__(self) -> "StubNeo4jClient":
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def verify_connectivity(self) -> None:
        return None

    def execute_read(self, _query: str) -> list[dict[str, str]]:
        snapshot_index = min(self.read_count, len(self.snapshots) - 1)
        self.read_count += 1
        return self.snapshots[snapshot_index]


class StubAnalyticsService:
    def __init__(self, _client: StubNeo4jClient) -> None:
        return None

    def execute(self, query: str) -> pd.DataFrame:
        if query == affinity_runner.PRODUCT_AFFINITY_SUMMARY_QUERY:
            return pd.DataFrame({"total_delivered_orders": [2]})
        if query == affinity_runner.PRODUCT_AFFINITY_METRICS_QUERY:
            return pd.DataFrame(columns=PRODUCT_AFFINITY_COLUMNS)
        raise AssertionError(f"Unexpected analytics query: {query}")


class StubAnalyticsExportService:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir

    def export(
        self,
        dataframe: pd.DataFrame,
        filename: str,
        overwrite: bool = False,
    ) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / filename
        dataframe.to_csv(path, index=False, mode="w" if overwrite else "x")
        return path


def _records(second_order: str = "ORD2") -> list[dict[str, str]]:
    return [
        {"order_id": "ORD1", "product_id": "PRD1"},
        {"order_id": second_order, "product_id": "PRD2"},
    ]


def _configure_runner(
    monkeypatch,
    tmp_path: Path,
    snapshots: list[list[dict[str, str]]],
) -> None:
    client = StubNeo4jClient(None, snapshots)
    monkeypatch.setattr(affinity_runner, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(
        affinity_runner.Neo4jConfig,
        "from_env",
        lambda: object(),
    )
    monkeypatch.setattr(
        affinity_runner,
        "Neo4jClient",
        lambda _config: client,
    )
    monkeypatch.setattr(
        affinity_runner,
        "AnalyticsService",
        StubAnalyticsService,
    )
    monkeypatch.setattr(
        affinity_runner,
        "AnalyticsExportService",
        lambda: StubAnalyticsExportService(
            tmp_path / "data" / "analytics"
        ),
    )


def test_affinity_run_exports_metadata_for_stable_delivered_pairs(
    tmp_path: Path,
    monkeypatch,
) -> None:
    snapshot = _records()
    _configure_runner(monkeypatch, tmp_path, [snapshot, snapshot])

    result = affinity_runner.main()

    assert result == 0
    metadata_path = (
        tmp_path
        / "data"
        / "analytics"
        / PRODUCT_AFFINITY_METADATA_FILENAME
    )
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    assert metadata["fingerprint"] == generate_fingerprint(
        [("ORD1", "PRD1"), ("ORD2", "PRD2")]
    )
    assert metadata["pair_count"] == 2
    assert (
        tmp_path / "data" / "analytics" / PRODUCT_AFFINITY_METRICS_CSV
    ).is_file()
    assert (
        tmp_path / "data" / "analytics" / PRODUCT_AFFINITY_SUMMARY_CSV
    ).is_file()


def test_affinity_run_aborts_if_delivered_pairs_change_during_extraction(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _configure_runner(
        monkeypatch,
        tmp_path,
        [_records(), _records(second_order="ORD3")],
    )

    result = affinity_runner.main()

    assert result == 1
    assert not (
        tmp_path
        / "data"
        / "analytics"
        / PRODUCT_AFFINITY_METADATA_FILENAME
    ).exists()
