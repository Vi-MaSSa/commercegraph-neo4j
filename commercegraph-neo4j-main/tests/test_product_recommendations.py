"""Tests for customer Product Recommendation ranking and persistence."""

import sys
from math import isclose, log
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
SCRIPTS_ROOT = PROJECT_ROOT / "scripts"
for import_root in (SOURCE_ROOT, SCRIPTS_ROOT):
    if str(import_root) not in sys.path:
        sys.path.insert(0, str(import_root))

from commercegraph.analytics.product_affinity_schema import (  # noqa: E402
    PRODUCT_AFFINITY_COLUMNS,
    PRODUCT_AFFINITY_SUMMARY_COLUMNS,
)
from commercegraph.analytics.product_recommendation_schema import (  # noqa: E402
    PRODUCT_RECOMMENDATION_COLUMNS,
    PRODUCT_RECOMMENDATION_HISTORY_COLUMNS,
    PRODUCT_RECOMMENDATION_HISTORY_CSV,
    PRODUCT_RECOMMENDATION_METADATA_COLUMNS,
    PRODUCT_RECOMMENDATION_METADATA_CSV,
    PRODUCT_RECOMMENDATIONS_CSV,
)
from commercegraph.analytics.product_recommendation_service import (  # noqa: E402
    ProductRecommendationService,
    RecommendationScoringConfig,
)
from commercegraph.analytics.query_loader import CypherQueryLoader  # noqa: E402
from commercegraph.dashboard.data_loader import (  # noqa: E402
    DashboardDataError,
    DashboardDataLoader,
)
from run_product_recommendations import ensure_outputs_available  # noqa: E402


def _pair(
    product_1: str,
    product_2: str,
    orders_with_product_1: int,
    orders_with_product_2: int,
    orders_containing_both: int,
    total_delivered_orders: int = 10,
) -> dict[str, object]:
    support = orders_containing_both / total_delivered_orders
    return {
        "product_1": product_1,
        "product_2": product_2,
        "orders_with_product_1": orders_with_product_1,
        "orders_with_product_2": orders_with_product_2,
        "orders_containing_both": orders_containing_both,
        "total_delivered_orders": total_delivered_orders,
        "support": support,
        "confidence_1_to_2": (
            orders_containing_both / orders_with_product_1
        ),
        "confidence_2_to_1": (
            orders_containing_both / orders_with_product_2
        ),
        "lift": (
            orders_containing_both
            * total_delivered_orders
            / (orders_with_product_1 * orders_with_product_2)
        ),
    }


def _history(*product_ids: str) -> pd.DataFrame:
    rows = [
        {
            "customer_id": "CUS1",
            "product_id": product_id,
            "product_name": f"Name {product_id}",
            "delivered_orders_with_product": 1,
        }
        for product_id in product_ids
    ]
    if not rows:
        rows.append(
            {
                "customer_id": "CUS1",
                "product_id": None,
                "product_name": None,
                "delivered_orders_with_product": 0,
            }
        )
    return pd.DataFrame(rows, columns=PRODUCT_RECOMMENDATION_HISTORY_COLUMNS)


def _catalog(*product_ids: str) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"product_id": product_id, "product_name": f"Name {product_id}"}
            for product_id in product_ids
        ],
        columns=("product_id", "product_name"),
    )


def _recommend(
    history: pd.DataFrame,
    pairs: list[dict[str, object]],
    top_n: int = 10,
    config: RecommendationScoringConfig | None = None,
) -> pd.DataFrame:
    return ProductRecommendationService().generate(
        histories=history,
        pair_metrics=pd.DataFrame(pairs, columns=PRODUCT_AFFINITY_COLUMNS),
        affinity_summary=pd.DataFrame(
            {"total_delivered_orders": [10]},
            columns=PRODUCT_AFFINITY_SUMMARY_COLUMNS,
        ),
        product_catalog=_catalog("A", "B", "C", "D"),
        top_n=top_n,
        config=config,
    )


def test_association_score_formula_and_directional_confidence() -> None:
    pairs = [_pair("A", "B", 4, 2, 2)]
    from_product_a = _recommend(
        _history("A"),
        pairs,
    )
    from_product_b = _recommend(_history("B"), pairs)

    recommendation = from_product_a.iloc[0]
    reverse_recommendation = from_product_b.iloc[0]
    expected_score = (
        0.50 * 0.5
        + 0.30 * min(1.0, max(0.0, log(2.5) / log(5)))
        + 0.20 * (2 / 5)
    ) * 100
    assert isclose(
        recommendation["recommendation_score"],
        expected_score,
        abs_tol=1e-6,
    )
    assert recommendation["confidence"] == 0.5
    assert reverse_recommendation["confidence"] == 1.0
    assert recommendation["source_product_id"] == "A"
    assert reverse_recommendation["source_product_id"] == "B"
    assert recommendation["co_occurrence"] == 2
    assert recommendation["recommendation_rank"] == 1


def test_candidate_from_multiple_sources_is_aggregated_once() -> None:
    pairs = [
        _pair("A", "B", 4, 3, 2),
        _pair("B", "C", 3, 2, 2),
    ]

    result = _recommend(_history("A", "C"), pairs)

    assert len(result.loc[result["recommended_product_id"].eq("B")]) == 1
    recommendation = result.loc[
        result["recommended_product_id"].eq("B")
    ].iloc[0]
    assert recommendation["supporting_source_count"] == 2
    assert set(recommendation["supporting_source_product_ids"].split(";")) == {
        "A",
        "C",
    }
    assert recommendation["supporting_cooccurrence"] == 4
    a_to_b = 0.50 * 0.5 + 0.30 * (log(20 / 12) / log(5)) + 0.20 * (2 / 5)
    c_to_b = 0.50 * 1.0 + 0.30 * (log(20 / 6) / log(5)) + 0.20 * (2 / 5)
    expected_final = (0.70 * max(a_to_b, c_to_b) + 0.30 * ((a_to_b + c_to_b) / 2)) * 100
    assert isclose(
        recommendation["recommendation_score"],
        expected_final,
        abs_tol=1e-6,
    )
    assert recommendation["source_product_id"] == "C"


def test_products_already_purchased_are_never_recommended() -> None:
    result = _recommend(
        _history("A", "B"),
        [_pair("A", "B", 4, 3, 2)],
    )

    assert result.empty


def test_unknown_catalog_products_are_never_recommended() -> None:
    result = ProductRecommendationService().generate(
        histories=_history("A"),
        pair_metrics=pd.DataFrame(
            [_pair("A", "B", 4, 3, 2)],
            columns=PRODUCT_AFFINITY_COLUMNS,
        ),
        affinity_summary=pd.DataFrame({"total_delivered_orders": [10]}),
        product_catalog=_catalog("A"),
    )

    assert result.empty


def test_history_query_counts_distinct_delivered_orders_not_item_units() -> None:
    query = CypherQueryLoader().load(
        "05_product_recommendations/02_customer_product_history.cypher"
    )

    assert "status: 'delivered'" in query
    assert "count(DISTINCT delivered_order)" in query
    assert "OPTIONAL MATCH" in query
    assert "quantity" not in query


def test_threshold_does_not_fall_back_and_top_n_is_respected() -> None:
    singleton = _pair("A", "B", 4, 4, 1)
    result = _recommend(
        _history("A"),
        [singleton],
        top_n=5,
        config=RecommendationScoringConfig(min_cooccurrence=2),
    )
    assert result.empty

    pairs = [
        _pair("A", "B", 4, 3, 2),
        _pair("A", "C", 4, 3, 2),
    ]
    top_one = _recommend(_history("A"), pairs, top_n=1)
    assert len(top_one) == 1
    assert top_one.iloc[0]["recommended_product_id"] == "B"


def test_no_history_and_empty_affinity_return_no_recommendations() -> None:
    empty_pairs = pd.DataFrame(columns=PRODUCT_AFFINITY_COLUMNS).to_dict(
        orient="records"
    )
    result = _recommend(_history(), empty_pairs)

    assert result.empty
    assert list(result.columns) == list(PRODUCT_RECOMMENDATION_COLUMNS)


def test_rankings_are_deterministic_for_equal_scores() -> None:
    pairs = [
        _pair("A", "C", 4, 3, 2),
        _pair("A", "B", 4, 3, 2),
    ]
    first = _recommend(_history("A"), pairs)
    second = _recommend(_history("A"), list(reversed(pairs)))

    assert first["recommended_product_id"].tolist() == ["B", "C"]
    assert first["recommended_product_id"].tolist() == second[
        "recommended_product_id"
    ].tolist()
    assert first["recommendation_rank"].tolist() == [1, 2]


def test_invalid_metrics_history_and_config_are_rejected() -> None:
    invalid_pair = _pair("A", "B", 4, 3, 2)
    invalid_pair["confidence_1_to_2"] = 1.2
    with pytest.raises(ValueError, match="valid ranges"):
        _recommend(_history("A"), [invalid_pair])

    invalid_history = _history("A")
    invalid_history.loc[0, "customer_id"] = None
    with pytest.raises(ValueError, match="empty customer IDs"):
        _recommend(invalid_history, [_pair("A", "B", 4, 3, 2)])

    with pytest.raises(ValueError, match="weights must sum"):
        RecommendationScoringConfig(confidence_weight=0.6).validate()


def test_dashboard_loader_accepts_no_history_and_empty_recommendations(
    tmp_path: Path,
) -> None:
    history = _history()
    history.to_csv(
        tmp_path / PRODUCT_RECOMMENDATION_HISTORY_CSV,
        index=False,
        encoding="utf-8",
    )
    pd.DataFrame(columns=PRODUCT_RECOMMENDATION_COLUMNS).to_csv(
        tmp_path / PRODUCT_RECOMMENDATIONS_CSV,
        index=False,
        encoding="utf-8",
    )
    pd.DataFrame(
        [
            {
                "requested_top_n": 10,
                "min_cooccurrence": 2,
                "confidence_weight": 0.5,
                "lift_weight": 0.3,
                "cooccurrence_weight": 0.2,
                "lift_cap": 5,
                "cooccurrence_cap": 5,
                "max_association_weight": 0.7,
                "mean_association_weight": 0.3,
                "customer_count": 1,
                "customers_with_history": 0,
                "recommendation_count": 0,
            }
        ],
        columns=PRODUCT_RECOMMENDATION_METADATA_COLUMNS,
    ).to_csv(
        tmp_path / PRODUCT_RECOMMENDATION_METADATA_CSV,
        index=False,
        encoding="utf-8",
    )

    loader = DashboardDataLoader(tmp_path)
    loaded_history = loader.load_product_recommendation_history()
    loaded_recommendations = loader.load_product_recommendations()
    loaded_metadata = loader.load_product_recommendation_metadata()
    assert loaded_history is not None
    assert loaded_history["product_id"].isna().all()
    assert loaded_recommendations is not None and loaded_recommendations.empty
    assert loaded_metadata is not None
    assert loaded_metadata.iloc[0]["min_cooccurrence"] == 2


def test_recommendation_loader_rejects_duplicate_customer_products(
    tmp_path: Path,
) -> None:
    history = pd.concat([_history("A"), _history("A")], ignore_index=True)
    history.to_csv(
        tmp_path / PRODUCT_RECOMMENDATION_HISTORY_CSV,
        index=False,
        encoding="utf-8",
    )

    with pytest.raises(DashboardDataError, match="duplicate customer products"):
        DashboardDataLoader(tmp_path).load_product_recommendation_history()


def test_batch_outputs_require_explicit_overwrite(tmp_path: Path) -> None:
    ensure_outputs_available(tmp_path, overwrite=False)
    (tmp_path / PRODUCT_RECOMMENDATIONS_CSV).write_text(
        "existing",
        encoding="utf-8",
    )

    with pytest.raises(FileExistsError):
        ensure_outputs_available(tmp_path, overwrite=False)

    ensure_outputs_available(tmp_path, overwrite=True)
