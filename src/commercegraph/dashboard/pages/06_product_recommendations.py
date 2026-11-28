"""Product Recommendation dashboard page."""

import logging
import sys
from pathlib import Path

import streamlit as st

SOURCE_ROOT = Path(__file__).resolve().parents[3]
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.dashboard.components import render_metric_cards  # noqa: E402
from commercegraph.dashboard.data_loader import (  # noqa: E402
    DashboardDataError,
    DashboardDataLoader,
)

logger = logging.getLogger(__name__)

st.title("Product Recommendations")
st.caption(
    "Recomendações personalizadas com base no histórico delivered e em "
    "associações de produtos observadas."
)

data_loader = DashboardDataLoader()
try:
    history = data_loader.load_product_recommendation_history()
    recommendations = data_loader.load_product_recommendations()
    metadata = data_loader.load_product_recommendation_metadata()
except DashboardDataError as error:
    logger.error(
        "Product Recommendation CSV is invalid (%s).",
        type(error).__name__,
    )
    st.error(f"Não foi possível carregar as recomendações: {error}")
    st.stop()

if history is None or recommendations is None or metadata is None:
    missing = [
        filename
        for filename, dataframe in (
            ("product_recommendation_history.csv", history),
            ("product_recommendations.csv", recommendations),
            ("product_recommendation_metadata.csv", metadata),
        )
        if dataframe is None
    ]
    st.warning(
        "A extração de Product Recommendation ainda não está disponível. "
        "Arquivos ausentes: " + ", ".join(missing)
    )
    st.info(
        "Gere primeiro os CSVs de Product Affinity e depois execute "
        "`python scripts/run_product_recommendations.py` na raiz do projeto."
    )
    st.stop()

if history.empty:
    st.info("Não há clientes disponíveis no histórico extraído.")
    st.stop()

batch = metadata.iloc[0]
customer_ids = sorted(history["customer_id"].astype(str).unique())
selected_customer = st.selectbox("Cliente", customer_ids)
max_top_n = int(batch["requested_top_n"])
top_n = st.slider(
    "Quantidade máxima de recomendações",
    min_value=1,
    max_value=max_top_n,
    value=min(5, max_top_n),
)

customer_history = history.loc[
    history["customer_id"].astype(str).eq(selected_customer)
].copy()
purchased_history = customer_history.loc[
    customer_history["product_id"].notna()
].sort_values("product_id")
customer_recommendations = recommendations.loc[
    recommendations["customer_id"].astype(str).eq(selected_customer)
].sort_values("recommendation_rank")

render_metric_cards(
    [
        ("Cliente", selected_customer, None),
        ("Produtos comprados", len(purchased_history), "Produtos distintos em pedidos delivered."),
        (
            "Recomendações disponíveis",
            len(customer_recommendations),
            "O threshold não é reduzido quando há poucos candidatos.",
        ),
    ]
)

st.caption(
    "Score heurístico (0–100), não probabilidade de compra: associação = "
    "0,50 × confidence direcional + 0,30 × min(1, max(0, ln(lift)/ln(5))) "
    "+ 0,20 × min(1, co-occurrence/5). O score final combina 70% da maior "
    "associação com 30% da média das associações das fontes. O lote usa "
    f"min_cooccurrence={int(batch['min_cooccurrence'])}; esse limite é uma "
    "regra operacional, não uma garantia de significância estatística. "
    "Os pesos iniciais devem ser avaliados posteriormente."
)

st.subheader("Histórico de compras entregues")
if purchased_history.empty:
    st.info(
        "Este cliente não possui produtos em pedidos delivered; por isso, "
        "não há recomendações personalizadas."
    )
else:
    history_display = purchased_history[
        [
            "product_id",
            "product_name",
            "delivered_orders_with_product",
        ]
    ].rename(
        columns={
            "product_id": "Produto",
            "product_name": "Nome do produto",
            "delivered_orders_with_product": "Pedidos entregues",
        }
    )
    st.dataframe(
        history_display,
        hide_index=True,
        alt="Produtos distintos comprados pelo cliente em pedidos entregues",
    )

st.subheader("Produtos recomendados")
visible_recommendations = customer_recommendations.head(top_n)
if visible_recommendations.empty:
    st.info(
        "Não há candidatos para este cliente com as associações e o threshold "
        "atuais. O sistema não reduz automaticamente min_cooccurrence."
    )
elif len(visible_recommendations) < top_n:
    st.info(
        f"Foram encontrados {len(visible_recommendations)} candidatos para "
        f"{top_n} posições solicitadas. O threshold não foi reduzido."
    )

if not visible_recommendations.empty:
    recommendation_display = visible_recommendations[
        [
            "recommendation_rank",
            "recommended_product_id",
            "recommended_product_name",
            "recommendation_score",
            "source_product_id",
            "supporting_source_product_ids",
            "supporting_source_count",
            "co_occurrence",
            "support",
            "confidence",
            "lift",
            "recommendation_reason",
        ]
    ].rename(
        columns={
            "recommendation_rank": "Ranking",
            "recommended_product_id": "Produto recomendado",
            "recommended_product_name": "Nome do produto",
            "recommendation_score": "Score (0–100)",
            "source_product_id": "Principal origem",
            "supporting_source_product_ids": "Produtos de origem",
            "supporting_source_count": "Origens de apoio",
            "co_occurrence": "Co-occurrence",
            "support": "Support",
            "confidence": "Confidence direcional",
            "lift": "Lift",
            "recommendation_reason": "Motivo",
        }
    )
    st.dataframe(
        recommendation_display,
        hide_index=True,
        alt="Recomendações, produtos de origem e métricas de associação",
    )

st.caption(
    "Candidatos já adquiridos são excluídos. Recomendações agregam produtos "
    "de origem distintos; produtos de origem e métricas exibidos identificam "
    "a associação individual mais forte, e a lista mostra todas as origens."
)
