"""Generate deterministic, explainable customer product recommendations."""

from dataclasses import dataclass
from math import isclose, isfinite, log

import pandas as pd

from commercegraph.analytics.product_affinity_schema import (
    PRODUCT_AFFINITY_COLUMNS,
    PRODUCT_AFFINITY_COUNT_COLUMNS,
    PRODUCT_AFFINITY_SUMMARY_COLUMNS,
    PRODUCT_AFFINITY_VALUE_COLUMNS,
)
from commercegraph.analytics.product_recommendation_schema import (
    PRODUCT_RECOMMENDATION_COLUMNS,
    PRODUCT_RECOMMENDATION_HISTORY_COLUMNS,
)


@dataclass(frozen=True)
class RecommendationScoringConfig:
    """Configurable thresholds and weights for association scoring."""

    min_cooccurrence: int = 2
    confidence_weight: float = 0.50
    lift_weight: float = 0.30
    cooccurrence_weight: float = 0.20
    lift_cap: float = 5.0
    cooccurrence_cap: float = 5.0
    max_association_weight: float = 0.70
    mean_association_weight: float = 0.30

    def validate(self) -> None:
        """Validate thresholds, caps, and normalized score weights."""
        if self.min_cooccurrence < 1:
            raise ValueError("min_cooccurrence must be at least one.")
        numeric_values = (
            self.confidence_weight,
            self.lift_weight,
            self.cooccurrence_weight,
            self.lift_cap,
            self.cooccurrence_cap,
            self.max_association_weight,
            self.mean_association_weight,
        )
        if not all(isfinite(value) for value in numeric_values):
            raise ValueError("Recommendation weights and caps must be finite.")
        if self.lift_cap <= 1 or self.cooccurrence_cap <= 0:
            raise ValueError(
                "lift_cap must exceed one and cooccurrence_cap must be positive."
            )
        if any(
            weight < 0
            for weight in (
                self.confidence_weight,
                self.lift_weight,
                self.cooccurrence_weight,
                self.max_association_weight,
                self.mean_association_weight,
            )
        ):
            raise ValueError("Recommendation weights cannot be negative.")
        if not isclose(
            self.confidence_weight + self.lift_weight + self.cooccurrence_weight,
            1.0,
            abs_tol=1e-9,
        ):
            raise ValueError("Association score weights must sum to one.")
        if not isclose(
            self.max_association_weight + self.mean_association_weight,
            1.0,
            abs_tol=1e-9,
        ):
            raise ValueError("Aggregation weights must sum to one.")


class ProductRecommendationService:
    """Build personalized recommendations from purchase history and affinity."""

    def generate(
        self,
        histories: pd.DataFrame,
        pair_metrics: pd.DataFrame,
        affinity_summary: pd.DataFrame,
        product_catalog: pd.DataFrame,
        top_n: int = 10,
        config: RecommendationScoringConfig | None = None,
    ) -> pd.DataFrame:
        """Return at most ``top_n`` deterministic recommendations per customer.

        Lift is capped in its normalized contribution and is only one part of
        each association score. Pairs below ``min_cooccurrence`` are filtered;
        the threshold is never reduced when too few candidates remain.
        """
        scoring = config or RecommendationScoringConfig()
        scoring.validate()
        if top_n < 1:
            raise ValueError("top_n must be at least one.")

        history = self._validate_history(histories)
        catalog = self._validate_catalog(product_catalog)
        pairs = self._validate_pair_columns(pair_metrics, affinity_summary)
        product_names = dict(
            zip(catalog["product_id"], catalog["product_name"])
        )
        associations_by_source = self._build_associations(
            pairs,
            set(product_names),
            scoring,
        )
        result_rows: list[dict[str, object]] = []

        for customer_id, customer_history in history.groupby(
            "customer_id",
            sort=True,
        ):
            purchased = set(
                customer_history["product_id"].dropna().astype(str)
            )
            valid_sources = purchased.intersection(product_names)
            candidate_associations: dict[str, list[dict[str, object]]] = {}
            for source_id in sorted(valid_sources):
                for association in associations_by_source.get(source_id, ()):
                    candidate_id = str(association["candidate_product_id"])
                    if candidate_id in purchased:
                        continue
                    candidate_associations.setdefault(candidate_id, []).append(
                        association
                    )

            ranked_candidates = []
            for candidate_id, associations in candidate_associations.items():
                unique_associations = self._unique_source_associations(
                    associations
                )
                ordered_sources = sorted(
                    unique_associations,
                    key=lambda association: (
                        -float(association["association_score"]),
                        -int(association["co_occurrence"]),
                        str(association["source_product_id"]),
                    ),
                )
                association_scores = [
                    float(association["association_score"])
                    for association in ordered_sources
                ]
                maximum_score = max(association_scores)
                mean_score = sum(association_scores) / len(association_scores)
                final_score = (
                    scoring.max_association_weight * maximum_score
                    + scoring.mean_association_weight * mean_score
                )
                supporting_cooccurrence = sum(
                    int(association["co_occurrence"])
                    for association in ordered_sources
                )
                ranked_candidates.append(
                    (
                        final_score,
                        supporting_cooccurrence,
                        candidate_id,
                        ordered_sources,
                        maximum_score,
                        mean_score,
                    )
                )

            ranked_candidates.sort(
                key=lambda candidate: (
                    -candidate[0],
                    -candidate[1],
                    candidate[2],
                )
            )
            for rank, candidate in enumerate(ranked_candidates[:top_n], start=1):
                (
                    final_score,
                    supporting_cooccurrence,
                    candidate_id,
                    ordered_sources,
                    maximum_score,
                    mean_score,
                ) = candidate
                primary = ordered_sources[0]
                source_id = str(primary["source_product_id"])
                source_count = len(ordered_sources)
                source_ids = [
                    str(association["source_product_id"])
                    for association in ordered_sources
                ]
                result_rows.append(
                    {
                        "customer_id": str(customer_id),
                        "recommended_product_id": candidate_id,
                        "recommended_product_name": product_names[candidate_id],
                        "recommendation_score": round(final_score * 100, 6),
                        "source_product_id": source_id,
                        "source_product_name": product_names[source_id],
                        "co_occurrence": int(primary["co_occurrence"]),
                        "support": float(primary["support"]),
                        "confidence": float(primary["confidence"]),
                        "lift": float(primary["lift"]),
                        "recommendation_rank": rank,
                        "recommendation_reason": (
                            f"Associado principalmente a {source_id} "
                            f"(confidence {float(primary['confidence']):.3f}, "
                            f"lift {float(primary['lift']):.3f}, "
                            f"co-occurrence "
                            f"{int(primary['co_occurrence'])}); apoiado por "
                            f"{source_count} produto(s) do histórico."
                        ),
                        "supporting_cooccurrence": supporting_cooccurrence,
                        "supporting_source_count": source_count,
                        "supporting_source_product_ids": ";".join(source_ids),
                        "max_association_score": round(maximum_score * 100, 6),
                        "mean_association_score": round(mean_score * 100, 6),
                    }
                )

        return pd.DataFrame(result_rows, columns=PRODUCT_RECOMMENDATION_COLUMNS)

    @staticmethod
    def _validate_history(histories: pd.DataFrame) -> pd.DataFrame:
        missing = [
            column
            for column in PRODUCT_RECOMMENDATION_HISTORY_COLUMNS
            if column not in histories.columns
        ]
        if missing:
            raise ValueError(
                "Customer history is missing columns: " + ", ".join(missing)
            )
        history = histories.loc[
            :, PRODUCT_RECOMMENDATION_HISTORY_COLUMNS
        ].copy()
        customers = history["customer_id"].astype("string")
        if customers.isna().any() or customers.str.strip().eq("").any():
            raise ValueError("Customer history contains empty customer IDs.")
        history["customer_id"] = customers
        products = history["product_id"].astype("string")
        if (
            products.notna()
            & products.str.strip().eq("").fillna(False)
        ).any():
            raise ValueError("Customer history contains empty product IDs.")
        history["product_id"] = products

        if history["product_name"].notna().any():
            names = history["product_name"].astype("string")
            if (names.notna() & names.str.strip().eq("").fillna(False)).any():
                raise ValueError("Customer history contains empty product names.")
            history["product_name"] = names

        counts = pd.to_numeric(
            history["delivered_orders_with_product"],
            errors="raise",
        )
        if (
            counts.isna().any()
            or counts.mod(1).ne(0).any()
            or counts.lt(0).any()
        ):
            raise ValueError("Customer history has invalid delivered-order counts.")
        history["delivered_orders_with_product"] = counts.astype("int64")

        has_product = history["product_id"].notna()
        if (
            history.loc[has_product, "delivered_orders_with_product"].lt(1).any()
            or history.loc[~has_product, "delivered_orders_with_product"].ne(0).any()
        ):
            raise ValueError("Customer history product and order counts disagree.")
        if history.duplicated(["customer_id", "product_id"]).any():
            raise ValueError("Customer history contains duplicate customer products.")
        return history

    @staticmethod
    def _validate_catalog(product_catalog: pd.DataFrame) -> pd.DataFrame:
        required = ("product_id", "product_name")
        missing = [column for column in required if column not in product_catalog]
        if missing:
            raise ValueError(
                "Product catalog is missing columns: " + ", ".join(missing)
            )
        catalog = product_catalog.loc[:, required].copy()
        product_ids = catalog["product_id"].astype("string")
        if (
            product_ids.isna().any()
            or product_ids.str.strip().eq("").any()
            or product_ids.duplicated().any()
        ):
            raise ValueError("Product catalog contains invalid product IDs.")
        catalog["product_id"] = product_ids
        names = catalog["product_name"].astype("string")
        if (names.notna() & names.str.strip().eq("").fillna(False)).any():
            raise ValueError("Product catalog contains empty product names.")
        catalog["product_name"] = names
        return catalog

    @staticmethod
    def _validate_pair_columns(
        pair_metrics: pd.DataFrame,
        affinity_summary: pd.DataFrame,
    ) -> pd.DataFrame:
        missing = [
            column
            for column in PRODUCT_AFFINITY_COLUMNS
            if column not in pair_metrics.columns
        ]
        if missing:
            raise ValueError(
                "Product Affinity metrics are missing columns: "
                + ", ".join(missing)
            )
        missing_summary = [
            column
            for column in PRODUCT_AFFINITY_SUMMARY_COLUMNS
            if column not in affinity_summary.columns
        ]
        if missing_summary:
            raise ValueError(
                "Product Affinity summary is missing columns: "
                + ", ".join(missing_summary)
            )
        if len(affinity_summary) != 1:
            raise ValueError("Product Affinity summary must contain one row.")

        total_orders = pd.to_numeric(
            affinity_summary["total_delivered_orders"],
            errors="raise",
        )
        if (
            total_orders.isna().any()
            or total_orders.mod(1).ne(0).any()
            or total_orders.lt(0).any()
        ):
            raise ValueError("Delivered-order summary contains invalid counts.")
        expected_total = int(total_orders.iloc[0])

        pairs = pair_metrics.loc[:, PRODUCT_AFFINITY_COLUMNS].copy()
        for column in ("product_1", "product_2"):
            values = pairs[column].astype("string")
            if values.isna().any() or values.str.strip().eq("").any():
                raise ValueError(
                    f"Product Affinity '{column}' contains empty IDs."
                )
            pairs[column] = values
        if pairs.duplicated(["product_1", "product_2"]).any():
            raise ValueError("Product Affinity contains duplicate product pairs.")
        if pairs["product_1"].ge(pairs["product_2"]).any():
            raise ValueError("Product Affinity pairs are not canonically ordered.")

        for column in PRODUCT_AFFINITY_COUNT_COLUMNS:
            values = pd.to_numeric(pairs[column], errors="raise")
            if (
                values.isna().any()
                or values.mod(1).ne(0).any()
                or values.lt(0).any()
            ):
                raise ValueError(
                    f"Product Affinity '{column}' contains invalid counts."
                )
            pairs[column] = values.astype("int64")
        for column in PRODUCT_AFFINITY_VALUE_COLUMNS:
            values = pd.to_numeric(pairs[column], errors="raise").astype(
                "float64"
            )
            if (
                values.isna().any()
                or values.isin((float("inf"), float("-inf"))).any()
                or values.lt(0).any()
            ):
                raise ValueError(
                    f"Product Affinity '{column}' contains invalid values."
                )
            pairs[column] = values

        if not pairs.empty:
            if (
                pairs["total_delivered_orders"].ne(expected_total).any()
                or pairs["orders_with_product_1"].lt(1).any()
                or pairs["orders_with_product_2"].lt(1).any()
                or pairs["orders_containing_both"].lt(1).any()
                or pairs["orders_with_product_1"].gt(expected_total).any()
                or pairs["orders_with_product_2"].gt(expected_total).any()
                or pairs["orders_containing_both"].gt(
                    pairs["orders_with_product_1"]
                ).any()
                or pairs["orders_containing_both"].gt(
                    pairs["orders_with_product_2"]
                ).any()
            ):
                raise ValueError("Product Affinity order counts are inconsistent.")
            if (
                pairs["support"].gt(1).any()
                or pairs["confidence_1_to_2"].gt(1).any()
                or pairs["confidence_2_to_1"].gt(1).any()
                or pairs["lift"].le(0).any()
            ):
                raise ValueError("Product Affinity metrics are outside valid ranges.")
        return pairs

    @staticmethod
    def _build_associations(
        pairs: pd.DataFrame,
        catalog_ids: set[str],
        config: RecommendationScoringConfig,
    ) -> dict[str, list[dict[str, object]]]:
        associations: dict[str, list[dict[str, object]]] = {}
        for row in pairs.to_dict(orient="records"):
            first = str(row["product_1"])
            second = str(row["product_2"])
            if (
                int(row["orders_containing_both"]) < config.min_cooccurrence
                or first not in catalog_ids
                or second not in catalog_ids
            ):
                continue
            lift = float(row["lift"])
            if lift <= 0:
                raise ValueError("Product Affinity lift must be greater than zero.")
            lift_score = min(1.0, max(0.0, log(lift) / log(config.lift_cap)))
            cooccurrence_score = min(
                1.0,
                int(row["orders_containing_both"]) / config.cooccurrence_cap,
            )
            for source_id, candidate_id, confidence_column in (
                (first, second, "confidence_1_to_2"),
                (second, first, "confidence_2_to_1"),
            ):
                confidence = float(row[confidence_column])
                association_score = (
                    config.confidence_weight * confidence
                    + config.lift_weight * lift_score
                    + config.cooccurrence_weight * cooccurrence_score
                )
                associations.setdefault(source_id, []).append(
                    {
                        "source_product_id": source_id,
                        "candidate_product_id": candidate_id,
                        "co_occurrence": int(row["orders_containing_both"]),
                        "support": float(row["support"]),
                        "confidence": confidence,
                        "lift": lift,
                        "association_score": association_score,
                    }
                )
        return associations

    @staticmethod
    def _unique_source_associations(
        associations: list[dict[str, object]],
    ) -> list[dict[str, object]]:
        unique: dict[str, dict[str, object]] = {}
        for association in associations:
            source_id = str(association["source_product_id"])
            if source_id in unique:
                raise ValueError(
                    "Duplicate affinity association for a source and candidate."
                )
            unique[source_id] = association
        return list(unique.values())
