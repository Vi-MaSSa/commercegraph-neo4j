"""Tests for customer analytics transformations."""

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

SOURCE_ROOT = Path(__file__).resolve().parents[1] / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.dashboard.customer_analytics import (  # noqa: E402
    build_customer_behavior_metrics,
    build_segment_distribution,
)
from commercegraph.dashboard.data_loader import (  # noqa: E402
    DashboardDataError,
    DashboardDataLoader,
)


class CustomerAnalyticsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.behavior = pd.DataFrame(
            [
                {
                    "customer_id": "CUS-A",
                    "total_orders": 2,
                    "delivered_orders": 1,
                    "gross_order_value": 150.0,
                    "delivered_order_value": 100.0,
                },
                {
                    "customer_id": "CUS-B",
                    "total_orders": 2,
                    "delivered_orders": 2,
                    "gross_order_value": 300.0,
                    "delivered_order_value": 200.0,
                },
                {
                    "customer_id": "CUS-C",
                    "total_orders": 0,
                    "delivered_orders": 0,
                    "gross_order_value": 0.0,
                    "delivered_order_value": 0.0,
                },
            ]
        )

    def test_metrics_use_all_orders_for_gross_and_delivered_only_for_ticket(self):
        metrics = build_customer_behavior_metrics(self.behavior)

        self.assertEqual(metrics.total_customers, 3)
        self.assertEqual(metrics.customers_with_orders, 2)
        self.assertEqual(metrics.total_orders, 4)
        self.assertEqual(metrics.gross_order_value, 450.0)
        self.assertEqual(metrics.delivered_order_value, 300.0)
        self.assertEqual(metrics.average_delivered_order_value, 100.0)
        self.assertEqual(
            metrics.ranking["customer_id"].tolist(),
            ["CUS-B", "CUS-A"],
        )

    def test_segment_distribution_requires_same_customer_population(self):
        segmentation = pd.DataFrame(
            {
                "customer_id": ["CUS-A", "CUS-B", "CUS-C"],
                "customer_segment": ["LOW_VALUE", "HIGH_VALUE", "NO_ORDERS"],
            }
        )

        distribution = build_segment_distribution(segmentation, self.behavior)

        self.assertEqual(int(distribution["customer_count"].sum()), 3)
        with self.assertRaisesRegex(ValueError, "different customers"):
            build_segment_distribution(segmentation.iloc[:2], self.behavior)

    def test_empty_behavior_data_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "no rows"):
            build_customer_behavior_metrics(self.behavior.iloc[:0])

    def test_missing_and_empty_customer_csvs_are_handled(self):
        with tempfile.TemporaryDirectory() as directory:
            loader = DashboardDataLoader(Path(directory))
            self.assertIsNone(loader.load_customer_purchase_behavior())

            csv_path = Path(directory) / "customer_purchase_behavior.csv"
            csv_path.write_text("customer_id,total_orders\n", encoding="utf-8")
            with self.assertRaisesRegex(DashboardDataError, "no rows"):
                loader.load_customer_purchase_behavior()


if __name__ == "__main__":
    unittest.main()
