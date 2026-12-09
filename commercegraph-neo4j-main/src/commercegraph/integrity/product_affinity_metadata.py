"""Metadata and integrity checks for Product Affinity artifacts."""

import json
import logging
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from uuid import UUID, uuid4

from commercegraph.integrity.neo4j_fingerprint import FingerprintSnapshot

logger = logging.getLogger(__name__)

PRODUCT_AFFINITY_METADATA_FILENAME = "product_affinity_metadata.json"
FINGERPRINT_ALGORITHM_VERSION = "sha256-json-v1"
FINGERPRINT_DATASET_VERSION = "delivered-order-product-pairs-v1"
PRODUCT_AFFINITY_ARTIFACT_TYPE = "product_affinity"
_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


class IntegrityStatus(str, Enum):
    """Possible outcomes when validating Product Affinity provenance."""

    VALID = "VALID"
    FINGERPRINT_MISMATCH = "FINGERPRINT_MISMATCH"
    METADATA_MISSING = "METADATA_MISSING"
    UNSUPPORTED_VERSION = "UNSUPPORTED_VERSION"
    INVALID_METADATA = "INVALID_METADATA"
    ARTIFACT_MISSING = "ARTIFACT_MISSING"


@dataclass(frozen=True)
class ProductAffinityMetadata:
    """Provenance for the metrics and summary produced in one run."""

    fingerprint: str
    algorithm_version: str
    generated_at: str
    pair_count: int
    dataset_version: str
    artifact_type: str
    execution_id: str


@dataclass(frozen=True)
class IntegrityValidationResult:
    """Explicit Product Affinity integrity status and explanation."""

    status: IntegrityStatus
    message: str

    @property
    def is_valid(self) -> bool:
        return self.status is IntegrityStatus.VALID


def create_product_affinity_metadata(
    snapshot: FingerprintSnapshot,
) -> ProductAffinityMetadata:
    """Build versioned provenance for the current Product Affinity run."""
    generated_at = (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )
    return ProductAffinityMetadata(
        fingerprint=snapshot.fingerprint,
        algorithm_version=FINGERPRINT_ALGORITHM_VERSION,
        generated_at=generated_at,
        pair_count=snapshot.pair_count,
        dataset_version=FINGERPRINT_DATASET_VERSION,
        artifact_type=PRODUCT_AFFINITY_ARTIFACT_TYPE,
        execution_id=str(uuid4()),
    )


def write_product_affinity_metadata(
    path: Path,
    metadata: ProductAffinityMetadata,
    overwrite: bool = False,
) -> Path:
    """Persist one JSON sidecar without storing connection details."""
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "w" if overwrite else "x"
    with path.open(mode, encoding="utf-8", newline="\n") as output:
        json.dump(asdict(metadata), output, ensure_ascii=False, indent=2)
        output.write("\n")
    logger.info(
        "Wrote Product Affinity provenance '%s' for execution %s.",
        path.name,
        metadata.execution_id,
    )
    return path


def validate_product_affinity_artifacts(
    metadata_path: Path,
    current_snapshot: FingerprintSnapshot,
    required_artifacts: tuple[Path, ...],
) -> IntegrityValidationResult:
    """Validate metadata, artifact availability, version, pair count, and hash."""
    missing_artifacts = [
        path.name for path in required_artifacts if not path.is_file()
    ]
    if missing_artifacts:
        return IntegrityValidationResult(
            IntegrityStatus.ARTIFACT_MISSING,
            "Required Product Affinity artifacts are missing: "
            + ", ".join(missing_artifacts),
        )
    if not metadata_path.is_file():
        return IntegrityValidationResult(
            IntegrityStatus.METADATA_MISSING,
            f"Product Affinity metadata is missing: {metadata_path.name}",
        )

    try:
        with metadata_path.open("r", encoding="utf-8") as source:
            raw_metadata = json.load(source)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        logger.warning(
            "Could not read Product Affinity metadata '%s' (%s).",
            metadata_path.name,
            type(error).__name__,
        )
        return IntegrityValidationResult(
            IntegrityStatus.INVALID_METADATA,
            "Product Affinity metadata is unreadable or is not valid JSON.",
        )

    validation_error = _validate_metadata_shape(raw_metadata)
    if validation_error:
        return IntegrityValidationResult(
            IntegrityStatus.INVALID_METADATA,
            validation_error,
        )

    if raw_metadata["algorithm_version"] != FINGERPRINT_ALGORITHM_VERSION:
        return IntegrityValidationResult(
            IntegrityStatus.UNSUPPORTED_VERSION,
            "Unsupported fingerprint algorithm version: "
            + raw_metadata["algorithm_version"],
        )
    if raw_metadata["dataset_version"] != FINGERPRINT_DATASET_VERSION:
        return IntegrityValidationResult(
            IntegrityStatus.UNSUPPORTED_VERSION,
            "Unsupported fingerprint dataset version: "
            + raw_metadata["dataset_version"],
        )

    if (
        raw_metadata["pair_count"] != current_snapshot.pair_count
        or raw_metadata["fingerprint"] != current_snapshot.fingerprint
    ):
        return IntegrityValidationResult(
            IntegrityStatus.FINGERPRINT_MISMATCH,
            "Current delivered order-product data differs from the Product "
            "Affinity execution.",
        )

    return IntegrityValidationResult(
        IntegrityStatus.VALID,
        "Product Affinity artifacts match the current delivered order-product data.",
    )


def _validate_metadata_shape(metadata: object) -> str | None:
    if not isinstance(metadata, dict):
        return "Metadata must be a JSON object."

    required_fields = {
        "fingerprint",
        "algorithm_version",
        "generated_at",
        "pair_count",
        "dataset_version",
        "artifact_type",
        "execution_id",
    }
    missing_fields = required_fields.difference(metadata)
    if missing_fields:
        return "Metadata is missing required fields: " + ", ".join(
            sorted(missing_fields)
        )

    if (
        not isinstance(metadata["fingerprint"], str)
        or not _SHA256_PATTERN.fullmatch(metadata["fingerprint"])
    ):
        return "Metadata fingerprint must be a lowercase 64-character SHA-256."
    for field in (
        "algorithm_version",
        "dataset_version",
        "artifact_type",
        "generated_at",
        "execution_id",
    ):
        if not isinstance(metadata[field], str) or not metadata[field].strip():
            return f"Metadata field '{field}' must be a non-empty string."
    if type(metadata["pair_count"]) is not int or metadata["pair_count"] < 0:
        return "Metadata pair_count must be a non-negative integer."
    if metadata["artifact_type"] != PRODUCT_AFFINITY_ARTIFACT_TYPE:
        return "Metadata artifact_type is not product_affinity."

    try:
        timestamp = datetime.fromisoformat(
            metadata["generated_at"].replace("Z", "+00:00")
        )
        if timestamp.tzinfo is None:
            return "Metadata generated_at must include a timezone."
        UUID(metadata["execution_id"])
    except ValueError:
        return "Metadata generated_at or execution_id is invalid."

    return None
