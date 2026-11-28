"""Tests for supplier analytics transformations and CSV validation."""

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
from commercegraph.dashboard.supplier_analytics import (  # noqa: E402
    build_supplier_analytics,
)


class SupplierAnalyticsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.coverage = pd.DataFrame(
            {
                "supplier_id": ["SUP-A", "SUP-B", "SUP-C"],
                "supplied_products": [2, 1, 0],
                "total_products": [5, 5, 5],
            }
        )
        self.dependency = pd.DataFrame(
            {
                "product_id": ["PROD-1", "PROD-2", "PROD-3", "PROD-4", "PROD-5"],
                "supplier_count": [0, 1, 1, 2, 2],
                "dependency_status": [
                    "NO_SUPPLIER",
                    "SINGLE_SUPPLIER",
                    "SINGLE_SUPPLIER",
                    "MULTIPLE_SUPPLIERS",
                    "MULTIPLE_SUPPLIERS",
                ],
            }
        )
        self.concentration = pd.DataFrame(
            {
                "supplier_id": ["SUP-A", "SUP-B"],
                "supplied_products": [2, 1],
                "total_supplier_product_associations": [3, 3],
                "supplier_share_percentage": [66.67, 33.33],
            }
        )
        self.hhi = pd.DataFrame(
            {
                "total_associations": [3],
                "total_suppliers": [2],
                "hhi_index": [5555.56],
                "concentration_level": ["HIGH_CONCENTRATION"],
            }
        )

    def test_supplier_kpis_tables_and_hhi_are_derived_from_query_data(self):
        data = build_supplier_analytics(
            self.coverage,
            self.dependency,
            self.concentration,
            self.hhi,
        )

        self.assertEqual(data.total_suppliers, 3)
        self.assertEqual(data.total_products, 5)
        self.assertEqual(data.products_without_supplier, 1)
        self.assertEqual(data.products_with_single_supplier, 2)
        self.assertEqual(data.products_with_multiple_suppliers, 2)
        self.assertEqual(data.hhi_index, 5555.56)
        self.assertEqual(data.concentration_level, "HIGH_CONCENTRATION")
        self.assertEqual(data.supplier_ranking.iloc[0]["supplier_id"], "SUP-A")
        self.assertEqual(
            data.supplier_table.loc[
                data.supplier_table["supplier_id"] == "SUP-C",
                "supplier_share_percentage",
            ].iloc[0],
            0.0,
        )
        self.assertEqual(
            int(data.product_dependency_distribution["product_count"].sum()),
            5,
        )

    def test_inconsistent_product_totals_are_rejected(self):
        coverage = self.coverage.copy()
        coverage["total_products"] = [5, 6, 5]

        with self.assertRaisesRegex(ValueError, "inconsistent total product"):
            build_supplier_analytics(
                coverage,
                self.dependency,
                self.concentration,
                self.hhi,
            )

    def test_missing_and_empty_supplier_csvs_are_handled(self):
        with tempfile.TemporaryDirectory() as directory:
            loader = DashboardDataLoader(Path(directory))
            self.assertIsNone(loader.load_supplier_product_coverage())

            csv_path = Path(directory) / "supplier_product_coverage.csv"
            csv_path.write_text(
                "supplier_id,supplied_products,total_products,"
                "catalog_coverage_percentage\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(DashboardDataError, "no rows"):
                loader.load_supplier_product_coverage()


if __name__ == "__main__":
    unittest.main()
