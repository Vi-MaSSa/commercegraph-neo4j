from hashlib import sha256
import json



def validate_pairs(
    pairs: list[tuple[str, str]],
) -> None:
    """Validate order-product pairs."""

    if pairs is None:
        raise ValueError("Pairs cannot be None.")

    for pair in pairs:
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError(
                "Each pair must be a tuple containing order_id and product_id."
            )

        order_id, product_id = pair

        if not isinstance(order_id, str) or not isinstance(product_id, str):
            raise TypeError(
                "Order ID and Product ID must be strings."
            )

        if not order_id.strip() or not product_id.strip():
            raise ValueError(
                "Order ID and Product ID cannot be empty or whitespace."
            )



def canonicalize_pairs(
    pairs: list[tuple[str, str]],
) -> list[tuple[str, str]]:
    """Deduplicate and sort order-product pairs."""

    validate_pairs(pairs)

    return sorted(set(pairs))


def serialize_pairs(
    pairs: list[tuple[str, str]],
) -> str:
    """Serialize canonical order-product pairs into deterministic JSON."""

    payload = {
        "version": "v1",
        "pairs": pairs,
    }

    return json.dumps(
        payload,
        separators=(",", ":"),
    )


def calculate_fingerprint(
    serialized: str,
) -> str:
    """Calculate a SHA-256 fingerprint from serialized data."""

    encoded = serialized.encode("utf-8")

    return sha256(encoded).hexdigest()


def generate_fingerprint(
    pairs: list[tuple[str, str]],
) -> str:
    """Validate, canonicalize, serialize and generate a SHA-256 fingerprint."""

    canonical = canonicalize_pairs(pairs)
    serialized = serialize_pairs(canonical)

    return calculate_fingerprint(serialized)


if __name__ == "__main__":
    pairs = [
        ("ORD002", "PRD001"),
        ("ORD001", "PRD002"),
        ("ORD001", "PRD001"),
        ("ORD001", "PRD001"),
    ]

    fingerprint = generate_fingerprint(pairs)

    print("Fingerprint:", fingerprint)
    print("Length:", len(fingerprint))