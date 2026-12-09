"""Tests for Product Affinity metadata and fingerprint validation."""

import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.integrity.neo4j_fingerprint import FingerprintSnapshot  # noqa: E402
from commercegraph.integrity.product_affinity_metadata import (  # noqa: E402
    IntegrityStatus,
    PRODUCT_AFFINITY_METADATA_FILENAME,
    create_product_affinity_metadata,
    validate_product_affinity_artifacts,
    write_product_affinity_metadata,
)
from shared.integrity.dataset_fingerprint import generate_fingerprint  # noqa: E402


@pytest.fixture
def snapshot() -> FingerprintSnapshot:
    pairs = [("ORD1", "PRD1"), ("ORD1", "PRD2")]
    return FingerprintSnapshot(generate_fingerprint(pairs), len(pairs))


@pytest.fixture
def artifact_paths(tmp_path: Path) -> tuple[Path, Path]:
    paths = (
        tmp_path / "product_affinity_metrics.csv",
        tmp_path / "product_affinity_summary.csv",
    )
    for path in paths:
        path.write_text("artifact\n", encoding="utf-8")
    return paths


def _write_metadata(
    path: Path,
    snapshot: FingerprintSnapshot,
    **overrides: object,
) -> None:
    metadata = create_product_affinity_metadata(snapshot)
    if overrides:
        metadata = replace(metadata, **overrides)
    write_product_affinity_metadata(path, metadata)


def test_valid_metadata_matches_current_fingerprint(
    tmp_path: Path,
    snapshot: FingerprintSnapshot,
    artifact_paths: tuple[Path, Path],
) -> None:
    metadata_path = tmp_path / PRODUCT_AFFINITY_METADATA_FILENAME
    _write_metadata(metadata_path, snapshot)

    result = validate_product_affinity_artifacts(
        metadata_path,
        snapshot,
        artifact_paths,
    )

    assert result.status is IntegrityStatus.VALID
    assert result.is_valid


def test_fingerprint_mismatch_is_rejected(
    tmp_path: Path,
    snapshot: FingerprintSnapshot,
    artifact_paths: tuple[Path, Path],
) -> None:
    metadata_path = tmp_path / PRODUCT_AFFINITY_METADATA_FILENAME
    different_snapshot = FingerprintSnapshot(
        generate_fingerprint([("ORD2", "PRD1")]),
        snapshot.pair_count,
    )
    _write_metadata(metadata_path, different_snapshot)

    result = validate_product_affinity_artifacts(
        metadata_path,
        snapshot,
        artifact_paths,
    )

    assert result.status is IntegrityStatus.FINGERPRINT_MISMATCH


def test_missing_metadata_is_not_valid(
    tmp_path: Path,
    snapshot: FingerprintSnapshot,
    artifact_paths: tuple[Path, Path],
) -> None:
    result = validate_product_affinity_artifacts(
        tmp_path / PRODUCT_AFFINITY_METADATA_FILENAME,
        snapshot,
        artifact_paths,
    )

    assert result.status is IntegrityStatus.METADATA_MISSING
    assert not result.is_valid


def test_unsupported_algorithm_version_is_rejected(
    tmp_path: Path,
    snapshot: FingerprintSnapshot,
    artifact_paths: tuple[Path, Path],
) -> None:
    metadata_path = tmp_path / PRODUCT_AFFINITY_METADATA_FILENAME
    _write_metadata(metadata_path, snapshot, algorithm_version="sha256-json-v2")

    result = validate_product_affinity_artifacts(
        metadata_path,
        snapshot,
        artifact_paths,
    )

    assert result.status is IntegrityStatus.UNSUPPORTED_VERSION


def test_unsupported_dataset_version_is_rejected(
    tmp_path: Path,
    snapshot: FingerprintSnapshot,
    artifact_paths: tuple[Path, Path],
) -> None:
    metadata_path = tmp_path / PRODUCT_AFFINITY_METADATA_FILENAME
    _write_metadata(metadata_path, snapshot, dataset_version="delivered-pairs-v2")

    result = validate_product_affinity_artifacts(
        metadata_path,
        snapshot,
        artifact_paths,
    )

    assert result.status is IntegrityStatus.UNSUPPORTED_VERSION


def test_invalid_metadata_is_rejected(
    tmp_path: Path,
    snapshot: FingerprintSnapshot,
    artifact_paths: tuple[Path, Path],
) -> None:
    metadata_path = tmp_path / PRODUCT_AFFINITY_METADATA_FILENAME
    metadata_path.write_text("{invalid json", encoding="utf-8")

    result = validate_product_affinity_artifacts(
        metadata_path,
        snapshot,
        artifact_paths,
    )

    assert result.status is IntegrityStatus.INVALID_METADATA


def test_pair_count_inconsistency_is_a_fingerprint_mismatch(
    tmp_path: Path,
    snapshot: FingerprintSnapshot,
    artifact_paths: tuple[Path, Path],
) -> None:
    metadata_path = tmp_path / PRODUCT_AFFINITY_METADATA_FILENAME
    _write_metadata(metadata_path, snapshot, pair_count=snapshot.pair_count + 1)

    result = validate_product_affinity_artifacts(
        metadata_path,
        snapshot,
        artifact_paths,
    )

    assert result.status is IntegrityStatus.FINGERPRINT_MISMATCH


def test_missing_affinity_csv_is_reported_as_missing_artifact(
    tmp_path: Path,
    snapshot: FingerprintSnapshot,
) -> None:
    metadata_path = tmp_path / PRODUCT_AFFINITY_METADATA_FILENAME
    _write_metadata(metadata_path, snapshot)
    required_artifacts = (
        tmp_path / "product_affinity_metrics.csv",
        tmp_path / "product_affinity_summary.csv",
    )

    result = validate_product_affinity_artifacts(
        metadata_path,
        snapshot,
        required_artifacts,
    )

    assert result.status is IntegrityStatus.ARTIFACT_MISSING


def test_metadata_records_iso_timestamp_and_execution_id(
    tmp_path: Path,
    snapshot: FingerprintSnapshot,
    artifact_paths: tuple[Path, Path],
) -> None:
    metadata_path = tmp_path / PRODUCT_AFFINITY_METADATA_FILENAME
    _write_metadata(metadata_path, snapshot)

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

    assert metadata["pair_count"] == snapshot.pair_count
    assert metadata["artifact_type"] == "product_affinity"
    assert metadata["generated_at"].endswith("Z")
    assert metadata["execution_id"]

    result = validate_product_affinity_artifacts(
        metadata_path,
        snapshot,
        artifact_paths,
    )
    assert result.status is IntegrityStatus.VALID
