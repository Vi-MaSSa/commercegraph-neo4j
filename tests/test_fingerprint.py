import pytest

from src.fingerprint import canonicalize_pairs
from src.fingerprint import serialize_pairs
from src.fingerprint import generate_fingerprint

def test_canonicalize_pairs_removes_duplicates():
    pairs = [
        ("ORD002", "PRD001"),
        ("ORD001", "PRD002"),
        ("ORD001", "PRD001"),
        ("ORD001", "PRD001"),
    ]

    result = canonicalize_pairs(pairs)

    expected = [
        ("ORD001", "PRD001"),
        ("ORD001", "PRD002"),
        ("ORD002", "PRD001"),
    ]

    assert result == expected


def test_canonicalize_pairs_rejects_invalid_pair():
    pairs = [
        ("ORD001",),  # type: ignore
    ]

    with pytest.raises(ValueError):
        canonicalize_pairs(pairs)


def test_canonicalize_pairs_rejects_non_string_ids():
    pairs = [
        (123, "PRD001"),  # type: ignore
    ]

    with pytest.raises(TypeError):
        canonicalize_pairs(pairs)

def test_canonicalize_pairs_rejects_empty_ids():
    invalid_pairs = [
        ("", "PRD001"),
        ("ORD001", ""),
        ("   ", "PRD001"),
        ("ORD001", "   "),
    ]

    for pairs in invalid_pairs:
        with pytest.raises(ValueError):
            canonicalize_pairs([pairs])
            
def test_serialize_pairs_is_deterministic():
    pairs = [
        ("ORD001", "PRD001"),
        ("ORD001", "PRD002"),
    ]

    result = serialize_pairs(pairs)

    expected = (
        '{"version":"v1","pairs":'
        '[["ORD001","PRD001"],["ORD001","PRD002"]]}'
    )

    assert result == expected
    
def test_generate_fingerprint_returns_expected_sha256():
    pairs = [
        ("ORD002", "PRD001"),
        ("ORD001", "PRD002"),
        ("ORD001", "PRD001"),
        ("ORD001", "PRD001"),
    ]

    result = generate_fingerprint(pairs)

    expected = (
        "9cf73853fe906618de58eafedfcc1df67b57d961"
        "ef5f4ac1d40ef377ca2dbea1"
    )

    assert result == expected
    assert len(result) == 64


def test_generate_fingerprint_is_independent_of_pair_order():
    pairs = [
        ("ORD001", "PRD001"),
        ("ORD001", "PRD002"),
        ("ORD002", "PRD001"),
    ]

    assert generate_fingerprint(pairs) == generate_fingerprint(list(reversed(pairs)))


def test_generate_fingerprint_is_independent_of_duplicate_pairs():
    pairs = [
        ("ORD001", "PRD001"),
        ("ORD001", "PRD002"),
    ]

    assert generate_fingerprint(pairs) == generate_fingerprint(
        pairs + [("ORD001", "PRD001")]
    )


def test_generate_fingerprint_changes_when_pair_is_added():
    pairs = [
        ("ORD001", "PRD001"),
        ("ORD001", "PRD002"),
    ]

    assert generate_fingerprint(pairs) != generate_fingerprint(
        pairs + [("ORD002", "PRD001")]
    )


def test_generate_fingerprint_changes_when_pair_is_removed():
    pairs = [
        ("ORD001", "PRD001"),
        ("ORD001", "PRD002"),
        ("ORD002", "PRD001"),
    ]

    assert generate_fingerprint(pairs) != generate_fingerprint(pairs[:-1])


def test_generate_fingerprint_is_deterministic_across_repeated_calls():
    pairs = [
        ("ORD002", "PRD001"),
        ("ORD001", "PRD002"),
        ("ORD001", "PRD001"),
    ]

    fingerprints = [generate_fingerprint(pairs) for _ in range(3)]

    assert fingerprints[0] == fingerprints[1] == fingerprints[2]


@pytest.mark.parametrize(
    "pair_with_extra_field",
    [
        ("ORD001", "PRD001", "product name"),
        ("ORD001", "PRD001", "quantity"),
        ("ORD001", "PRD001", "price"),
    ],
)
def test_generate_fingerprint_rejects_fields_outside_pair_contract(
    pair_with_extra_field,
):
    with pytest.raises(ValueError, match="tuple containing order_id and product_id"):
        generate_fingerprint([pair_with_extra_field])