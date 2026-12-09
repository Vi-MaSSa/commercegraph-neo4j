"""Transform supplier analytics query results for dashboard presentation."""

from dataclasses import dataclass
from math import isclose

import pandas as pd


@dataclass(frozen=True)
class SupplierAnalyticsData:
    """Validated supplier KPIs and display-ready tables."""

    total_suppliers: int | None
    total_products: int | None
    products_without_supplier: int | None
    products_with_single_supplier: int | None
    products_with_multiple_suppliers: int | None
    hhi_index: float | None
    concentration_level: str | None
    supplier_ranking: pd.DataFrame | None
    supplier_participation: pd.DataFrame | None
    product_dependency_distribution: pd.DataFrame | None
    supplier_table: pd.DataFrame | None


def build_supplier_analytics(
    coverage: pd.DataFrame | None,
    dependency: pd.DataFrame | None,
    concentration: pd.DataFrame | None,
    hhi: pd.DataFrame | None,
) -> SupplierAnalyticsData:
    """Validate cross-query consistency and derive supplier dashboard data."""
    total_suppliers: int | None = None
    coverage_product_total: int | None = None
    ranking: pd.DataFrame | None = None
    supplier_table: pd.DataFrame | None = None

    if coverage is not None:
        _require_columns(
            coverage,
            ("supplier_id", "supplied_products", "total_products"),
            "supplier coverage",
        )
        if coverage.empty:
            raise ValueError("Supplier coverage data contains no rows.")
        if coverage["supplier_id"].isna().any():
            raise ValueError("Supplier coverage data contains an empty supplier ID.")
        if coverage["supplier_id"].duplicated().any():
            raise ValueError("Supplier coverage data contains duplicate suppliers.")
        if coverage["total_products"].nunique() != 1:
            raise ValueError(
                "Supplier coverage rows contain inconsistent total product counts."
            )
        total_suppliers = len(coverage)
        coverage_product_total = int(coverage["total_products"].iloc[0])
        ranking = _build_supplier_ranking(coverage)

    products_without_supplier: int | None = None
    products_with_single_supplier: int | None = None
    products_with_multiple_suppliers: int | None = None
    total_products = coverage_product_total
    dependency_distribution: pd.DataFrame | None = None

    if dependency is not None:
        _require_columns(
            dependency,
            ("product_id", "supplier_count", "dependency_status"),
            "product dependency",
        )
        if dependency.empty:
            raise ValueError("Product dependency data contains no rows.")
        if dependency["product_id"].isna().any():
            raise ValueError("Product dependency data contains an empty product ID.")
        if dependency["product_id"].duplicated().any():
            raise ValueError("Product dependency data contains duplicate products.")
        if dependency["supplier_count"].isna().any() or (
            dependency["supplier_count"] < 0
        ).any():
            raise ValueError("Product dependency data contains invalid supplier counts.")

        expected_status = dependency["supplier_count"].map(
            lambda count: (
                "NO_SUPPLIER"
                if count == 0
                else "SINGLE_SUPPLIER"
                if count == 1
                else "MULTIPLE_SUPPLIERS"
            )
        )
        if expected_status.ne(dependency["dependency_status"]).any():
            raise ValueError(
                "Product dependency status does not match the supplier count."
            )
        total_products = len(dependency)
        if (
            coverage_product_total is not None
            and total_products != coverage_product_total
        ):
            raise ValueError(
                "Supplier coverage and product dependency contain different "
                "product totals."
            )
        products_without_supplier = int(
            dependency["supplier_count"].eq(0).sum()
        )
        products_with_single_supplier = int(
            dependency["supplier_count"].eq(1).sum()
        )
        products_with_multiple_suppliers = int(
            dependency["supplier_count"].gt(1).sum()
        )
        dependency_distribution = (
            dependency.groupby("supplier_count", as_index=False)
            .size()
            .rename(columns={"size": "product_count"})
            .sort_values("supplier_count", kind="stable")
            .reset_index(drop=True)
        )
    supplier_participation: pd.DataFrame | None = None
    if concentration is not None:
        _require_columns(
            concentration,
            (
                "supplier_id",
                "supplied_products",
                "total_supplier_product_associations",
                "supplier_share_percentage",
            ),
            "supplier concentration",
        )
        if concentration.empty:
            raise ValueError("Supplier concentration data contains no rows.")
        if concentration["supplier_id"].isna().any():
            raise ValueError(
                "Supplier concentration data contains an empty supplier ID."
            )
        if concentration["supplier_id"].duplicated().any():
            raise ValueError(
                "Supplier concentration data contains duplicate suppliers."
            )
        if concentration["total_supplier_product_associations"].nunique() != 1:
            raise ValueError(
                "Supplier concentration rows contain inconsistent association totals."
            )
        association_total = int(
            concentration["total_supplier_product_associations"].iloc[0]
        )
        if coverage is not None:
            if association_total != int(coverage["supplied_products"].sum()):
                raise ValueError(
                    "Supplier concentration total does not match supplier coverage."
                )
            coverage_counts = coverage.set_index("supplier_id")["supplied_products"]
            concentration_counts = concentration.set_index("supplier_id")[
                "supplied_products"
            ]
            if not concentration_counts.index.isin(coverage_counts.index).all():
                raise ValueError(
                    "Supplier concentration contains suppliers missing from coverage."
                )
            if not concentration_counts.eq(
                coverage_counts.reindex(concentration_counts.index)
            ).all():
                raise ValueError(
                    "Supplier concentration product counts do not match coverage."
                )
            covered_suppliers = set(
                coverage.loc[
                    coverage["supplied_products"].gt(0), "supplier_id"
                ]
            )
            if covered_suppliers != set(concentration["supplier_id"]):
                raise ValueError(
                    "Supplier coverage and concentration contain different suppliers."
                )
        tolerance = 0.005 * len(concentration) + 0.01
        if not isclose(
            float(concentration["supplier_share_percentage"].sum()),
            100.0,
            rel_tol=0.0,
            abs_tol=tolerance,
        ):
            raise ValueError(
                "Supplier participation percentages do not sum to 100%."
            )
        supplier_participation = (
            concentration[
                ["supplier_id", "supplier_share_percentage"]
            ]
            .sort_values(
                ["supplier_share_percentage", "supplier_id"],
                ascending=[False, True],
                kind="stable",
            )
            .reset_index(drop=True)
        )
        if coverage is not None and ranking is not None:
            supplier_table = ranking.merge(
                concentration[["supplier_id", "supplier_share_percentage"]],
                on="supplier_id",
                how="left",
                validate="one_to_one",
            )
            zero_coverage = supplier_table["supplied_products"].eq(0)
            supplier_table.loc[zero_coverage, "supplier_share_percentage"] = (
                supplier_table.loc[zero_coverage, "supplier_share_percentage"]
                .fillna(0.0)
            )
            if supplier_table.loc[
                ~zero_coverage, "supplier_share_percentage"
            ].isna().any():
                raise ValueError(
                    "A supplier with products is missing its concentration share."
                )

    hhi_index: float | None = None
    concentration_level: str | None = None
    if hhi is not None:
        _require_columns(
            hhi,
            (
                "total_associations",
                "total_suppliers",
                "hhi_index",
                "concentration_level",
            ),
            "supplier HHI",
        )
        if len(hhi) != 1:
            raise ValueError("Supplier HHI data must contain exactly one row.")
        hhi_index = float(hhi["hhi_index"].iloc[0])
        if not 0 <= hhi_index <= 10000:
            raise ValueError("Supplier HHI index must be between 0 and 10000.")
        concentration_level = str(hhi["concentration_level"].iloc[0])
        if coverage is not None:
            if int(hhi["total_associations"].iloc[0]) != int(
                coverage["supplied_products"].sum()
            ):
                raise ValueError(
                    "Supplier HHI total does not match supplier coverage."
                )
            if int(hhi["total_suppliers"].iloc[0]) != int(
                coverage["supplied_products"].gt(0).sum()
            ):
                raise ValueError(
                    "Supplier HHI supplier count does not match coverage."
                )
        if concentration is not None:
            if int(hhi["total_associations"].iloc[0]) != int(
                concentration["total_supplier_product_associations"].iloc[0]
            ):
                raise ValueError(
                    "Supplier HHI and concentration totals do not match."
                )
            if int(hhi["total_suppliers"].iloc[0]) != len(concentration):
                raise ValueError(
                    "Supplier HHI and concentration supplier counts do not match."
                )

    return SupplierAnalyticsData(
        total_suppliers=total_suppliers,
        total_products=total_products,
        products_without_supplier=products_without_supplier,
        products_with_single_supplier=products_with_single_supplier,
        products_with_multiple_suppliers=products_with_multiple_suppliers,
        hhi_index=hhi_index,
        concentration_level=concentration_level,
        supplier_ranking=ranking,
        supplier_participation=supplier_participation,
        product_dependency_distribution=dependency_distribution,
        supplier_table=supplier_table,
    )


def _build_supplier_ranking(coverage: pd.DataFrame) -> pd.DataFrame:
    ranking = coverage[["supplier_id", "supplied_products"]].sort_values(
        ["supplied_products", "supplier_id"],
        ascending=[False, True],
        kind="stable",
    ).reset_index(drop=True)
    ranking.insert(0, "ranking", range(1, len(ranking) + 1))
    return ranking


def _require_columns(
    dataframe: pd.DataFrame,
    columns: tuple[str, ...],
    dataset_name: str,
) -> None:
    missing_columns = [
        column for column in columns if column not in dataframe.columns
    ]
    if missing_columns:
        raise ValueError(
            f"{dataset_name} data is missing columns: "
            + ", ".join(missing_columns)
        )
