"""Tests for product analytics transformations and CSV validation."""

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

SOURCE_ROOT = Path(__file__).resolve().parents[1] / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.dashboard.data_loader import (  # noqa: E402
    DashboardDataError,
    DashboardDataLoader,
)
from commercegraph.dashboard.product_analytics import (  # noqa: E402
    build_product_analytics,
)
from commercegraph.analytics.export_service import (  # noqa: E402
    AnalyticsExportService,
)


class ProductAnalyticsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.performance = pd.DataFrame(
            [
                {
                    "product_id": "PROD-A",
                    "current_product_price": 11.0,
                    "delivered_orders": 2,
                    "units_sold": 3,
                    "delivered_order_value": 27.0,
                    "average_unit_sale_price": 9.0,
                },
                {
                    "product_id": "PROD-B",
                    "current_product_price": 20.0,
                    "delivered_orders": 1,
                    "units_sold": 2,
                    "delivered_order_value": 50.0,
                    "average_unit_sale_price": 25.0,
                },
                {
                    "product_id": "PROD-C",
                    "current_product_price": None,
                    "delivered_orders": 1,
                    "units_sold": 1,
                    "delivered_order_value": 8.0,
                    "average_unit_sale_price": 8.0,
                },
                {
                    "product_id": "PROD-D",
                    "current_product_price": 10.0,
                    "delivered_orders": 0,
                    "units_sold": 0,
                    "delivered_order_value": 0.0,
                    "average_unit_sale_price": 0.0,
                },
            ]
        )

    def test_metrics_and_rankings_use_delivered_transaction_values(self):
        metrics = build_product_analytics(self.performance)

        self.assertEqual(metrics.total_products, 4)
        self.assertEqual(metrics.products_with_delivered_sales, 3)
        self.assertEqual(metrics.products_without_delivered_sales, 1)
        self.assertEqual(metrics.total_units_sold, 6)
        self.assertEqual(metrics.delivered_order_value, 85.0)
        self.assertAlmostEqual(metrics.average_effective_unit_price, 85 / 6)
        self.assertEqual(
            metrics.ranking_by_value["product_id"].tolist(),
            ["PROD-B", "PROD-A", "PROD-C"],
        )
        self.assertEqual(
            metrics.ranking_by_units["product_id"].tolist(),
            ["PROD-A", "PROD-B", "PROD-C"],
        )
        self.assertEqual(
            metrics.price_comparison["product_id"].tolist(),
            ["PROD-A", "PROD-B"],
        )
        self.assertEqual(len(metrics.product_table), 4)
        self.assertEqual(
            metrics.product_table.iloc[0]["current_product_price"],
            20.0,
        )
        self.assertEqual(
            metrics.product_table.iloc[0]["average_unit_sale_price"],
            25.0,
        )

    def test_products_without_delivered_units_have_no_average(self):
        no_sales = self.performance.iloc[[3]].copy()

        metrics = build_product_analytics(no_sales)

        self.assertEqual(metrics.products_with_delivered_sales, 0)
        self.assertEqual(metrics.products_without_delivered_sales, 1)
        self.assertEqual(metrics.total_units_sold, 0)
        self.assertIsNone(metrics.average_effective_unit_price)
        self.assertTrue(metrics.ranking_by_value.empty)
        self.assertTrue(metrics.ranking_by_units.empty)
        self.assertTrue(metrics.price_comparison.empty)

    def test_empty_and_duplicate_product_data_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "no rows"):
            build_product_analytics(self.performance.iloc[:0])

        duplicate = pd.concat(
            [self.performance, self.performance.iloc[[0]]],
            ignore_index=True,
        )
        with self.assertRaisesRegex(ValueError, "duplicate products"):
            build_product_analytics(duplicate)

    def test_product_loader_allows_missing_catalog_price(self):
        with tempfile.TemporaryDirectory() as directory:
            loader = DashboardDataLoader(Path(directory))
            self.assertIsNone(loader.load_product_performance())

            self.performance.to_csv(
                Path(directory) / "product_performance.csv",
                index=False,
                encoding="utf-8",
            )
            loaded = loader.load_product_performance()

        self.assertIsNotNone(loaded)
        self.assertTrue(pd.isna(loaded.loc[2, "current_product_price"]))
        self.assertEqual(loaded.loc[0, "units_sold"], 3)

    def test_empty_or_invalid_product_csv_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            loader = DashboardDataLoader(Path(directory))
            csv_path = Path(directory) / "product_performance.csv"
            csv_path.write_text(
                "product_id,current_product_price,delivered_orders,"
                "units_sold,delivered_order_value,average_unit_sale_price\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(DashboardDataError, "no rows"):
                loader.load_product_performance()

            self.performance.assign(units_sold=["bad", 2, 1, 0]).to_csv(
                csv_path,
                index=False,
                encoding="utf-8",
            )
            with self.assertRaisesRegex(DashboardDataError, "non-numeric"):
                loader.load_product_performance()

    def test_existing_product_csv_requires_explicit_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            exporter = AnalyticsExportService(Path(directory))
            original = pd.DataFrame({"value": [1]})
            replacement = pd.DataFrame({"value": [2]})
            output_path = exporter.export(original, "product_performance.csv")

            with self.assertRaises(FileExistsError):
                exporter.export(replacement, "product_performance.csv")

            exporter.export(
                replacement,
                "product_performance.csv",
                overwrite=True,
            )
            self.assertEqual(
                pd.read_csv(output_path).loc[0, "value"],
                2,
            )


if __name__ == "__main__":
    unittest.main()
