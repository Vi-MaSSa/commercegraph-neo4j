"""Tests for Product Affinity validation, metrics, and CSV behavior."""

import sys
from pathlib import Path

import pandas as pd
import pytest

SOURCE_ROOT = Path(__file__).resolve().parents[1] / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.analytics.export_service import AnalyticsExportService  # noqa: E402
from commercegraph.analytics.product_affinity_schema import (  # noqa: E402
    PRODUCT_AFFINITY_COLUMNS,
    PRODUCT_AFFINITY_METRICS_CSV,
    PRODUCT_AFFINITY_SUMMARY_CSV,
)
from commercegraph.analytics.query_loader import CypherQueryLoader  # noqa: E402
from commercegraph.dashboard.data_loader import (  # noqa: E402
    DashboardDataError,
    DashboardDataLoader,
)
from commercegraph.dashboard.product_affinity import (  # noqa: E402
    build_product_affinity,
)


@pytest.fixture
def pair_metrics() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "product_1": "A",
                "product_2": "B",
                "orders_with_product_1": 3,
                "orders_with_product_2": 2,
                "orders_containing_both": 2,
                "total_delivered_orders": 5,
                "support": 0.4,
                "confidence_1_to_2": 2 / 3,
                "confidence_2_to_1": 1.0,
                "lift": 5 / 3,
            },
            {
                "product_1": "A",
                "product_2": "C",
                "orders_with_product_1": 3,
                "orders_with_product_2": 2,
                "orders_containing_both": 1,
                "total_delivered_orders": 5,
                "support": 0.2,
                "confidence_1_to_2": 1 / 3,
                "confidence_2_to_1": 0.5,
                "lift": 5 / 6,
            },
        ],
        columns=PRODUCT_AFFINITY_COLUMNS,
    )


@pytest.fixture
def summary() -> pd.DataFrame:
    return pd.DataFrame({"total_delivered_orders": [5]})


def test_metrics_directional_confidence_and_rankings(
    pair_metrics: pd.DataFrame,
    summary: pd.DataFrame,
) -> None:
    affinity = build_product_affinity(pair_metrics, summary)

    assert affinity.total_pairs == 2
    assert affinity.total_delivered_orders == 5
    assert affinity.ranking_by_cooccurrence["pair_label"].tolist() == [
        "A + B",
        "A + C",
    ]
    assert affinity.ranking_by_lift["pair_label"].tolist() == [
        "A + B",
        "A + C",
    ]
    top_association = affinity.ranking_by_confidence.iloc[0]
    assert top_association["association_label"] == "B → A"
    assert top_association["confidence"] == 1.0
    assert set(affinity.ranking_by_confidence["association_label"]) == {
        "A → B",
        "B → A",
        "A → C",
        "C → A",
    }


def test_empty_pair_dataframe_keeps_delivered_order_count(
    summary: pd.DataFrame,
) -> None:
    empty_metrics = pd.DataFrame(columns=PRODUCT_AFFINITY_COLUMNS)

    affinity = build_product_affinity(empty_metrics, summary)

    assert affinity.total_pairs == 0
    assert affinity.total_delivered_orders == 5
    assert affinity.ranking_by_cooccurrence.empty
    assert affinity.ranking_by_lift.empty
    assert affinity.ranking_by_confidence.empty
    assert affinity.pair_table.empty


def test_query_deduplicates_products_before_generating_pairs() -> None:
    query = CypherQueryLoader().load(
        "03_customer_behavior/04_product_affinity_metrics.cypher"
    )

    deduplication = query.index("collect(DISTINCT p.product_id)")
    pair_generation = query.index("UNWIND product_ids AS product_1")
    assert deduplication < pair_generation
    assert "status: 'delivered'" in query
    assert "WHERE product_1 < product_2" in query


def test_invalid_rows_and_metrics_are_rejected(
    pair_metrics: pd.DataFrame,
    summary: pd.DataFrame,
) -> None:
    null_product = pair_metrics.copy()
    null_product.loc[0, "product_1"] = None
    with pytest.raises(ValueError, match="empty IDs"):
        build_product_affinity(null_product, summary)

    wrong_lift = pair_metrics.copy()
    wrong_lift.loc[0, "lift"] = 2.0
    with pytest.raises(ValueError, match="lift"):
        build_product_affinity(wrong_lift, summary)

    duplicate_pair = pd.concat(
        [pair_metrics, pair_metrics.iloc[[0]]],
        ignore_index=True,
    )
    with pytest.raises(ValueError, match="duplicate product pairs"):
        build_product_affinity(duplicate_pair, summary)

    reversed_pair = pair_metrics.copy()
    reversed_pair.loc[0, ["product_1", "product_2"]] = ["B", "A"]
    with pytest.raises(ValueError, match="ordered by product ID"):
        build_product_affinity(reversed_pair, summary)


def test_header_only_pair_csv_is_valid_but_null_rows_are_not(
    tmp_path: Path,
    pair_metrics: pd.DataFrame,
    summary: pd.DataFrame,
) -> None:
    loader = DashboardDataLoader(tmp_path)
    pair_metrics.iloc[:0].to_csv(
        tmp_path / PRODUCT_AFFINITY_METRICS_CSV,
        index=False,
        encoding="utf-8",
    )
    summary.to_csv(
        tmp_path / PRODUCT_AFFINITY_SUMMARY_CSV,
        index=False,
        encoding="utf-8",
    )

    loaded_empty = loader.load_product_affinity_metrics()
    loaded_summary = loader.load_product_affinity_summary()
    assert loaded_empty is not None and loaded_empty.empty
    assert loaded_summary is not None
    assert build_product_affinity(loaded_empty, loaded_summary).total_pairs == 0

    pair_metrics.assign(product_1=[None, "A"]).to_csv(
        tmp_path / PRODUCT_AFFINITY_METRICS_CSV,
        index=False,
        encoding="utf-8",
    )
    with pytest.raises(DashboardDataError, match="empty 'product_1'"):
        loader.load_product_affinity_metrics()


def test_metrics_and_summary_csvs_require_explicit_overwrite(
    tmp_path: Path,
    pair_metrics: pd.DataFrame,
    summary: pd.DataFrame,
) -> None:
    exporter = AnalyticsExportService(tmp_path)
    metrics_path = exporter.export(
        pair_metrics,
        PRODUCT_AFFINITY_METRICS_CSV,
    )
    summary_path = exporter.export(
        summary,
        PRODUCT_AFFINITY_SUMMARY_CSV,
    )

    with pytest.raises(FileExistsError):
        exporter.export(
            pair_metrics.iloc[:1],
            PRODUCT_AFFINITY_METRICS_CSV,
        )

    exporter.export(
        pair_metrics.iloc[:1],
        PRODUCT_AFFINITY_METRICS_CSV,
        overwrite=True,
    )
    assert len(pd.read_csv(metrics_path)) == 1
    assert len(pd.read_csv(summary_path)) == 1
