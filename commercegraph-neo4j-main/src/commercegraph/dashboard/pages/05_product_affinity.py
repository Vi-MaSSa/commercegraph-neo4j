"""Product Affinity dashboard page."""

import logging
import sys
from pathlib import Path

import streamlit as st

SOURCE_ROOT = Path(__file__).resolve().parents[3]
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.dashboard.components import (
    render_metric_cards,
    render_plotly_chart,
)
from commercegraph.dashboard.data_loader import (
    DashboardDataError,
    DashboardDataLoader,
)
from commercegraph.dashboard.product_affinity import build_product_affinity
from commercegraph.visualization.charts import create_bar_chart

logger = logging.getLogger(__name__)

st.title("Product Affinity")
st.caption(
    "Associações entre produtos observadas em pedidos com status delivered."
)

data_loader = DashboardDataLoader()
try:
    pair_metrics = data_loader.load_product_affinity_metrics()
    summary = data_loader.load_product_affinity_summary()
except DashboardDataError as error:
    logger.error(
        "Product Affinity CSV is invalid (%s).",
        type(error).__name__,
    )
    st.error(f"Não foi possível carregar os dados de Product Affinity: {error}")
    st.stop()

if pair_metrics is None or summary is None:
    missing_files = []
    if pair_metrics is None:
        missing_files.append("product_affinity_metrics.csv")
    if summary is None:
        missing_files.append("product_affinity_summary.csv")
    st.warning(
        "Os dados de Product Affinity ainda não estão disponíveis. Arquivos "
        "ausentes: " + ", ".join(missing_files)
    )
    st.info(
        "Gere os resultados executando "
        "`python scripts/run_product_affinity.py` na raiz do projeto."
    )
    st.stop()

try:
    affinity = build_product_affinity(pair_metrics, summary)
except (TypeError, ValueError) as error:
    logger.error(
        "Product Affinity data is inconsistent (%s).",
        type(error).__name__,
    )
    st.error(f"Os dados de Product Affinity são inconsistentes: {error}")
    st.stop()

render_metric_cards(
    [
        (
            "Pares de produtos",
            affinity.total_pairs,
            "Pares distintos com co-occurrence em pelo menos um pedido entregue.",
        ),
        (
            "Pedidos analisados",
            affinity.total_delivered_orders,
            "Total de pedidos delivered, incluindo pedidos sem produtos associados.",
        ),
    ]
)

st.caption(
    "Co-occurrence conta pedidos distintos, não unidades. Support = pedidos "
    "com ambos / pedidos delivered. Confidence A→B = pedidos com ambos / "
    "pedidos com A; confidence B→A usa pedidos com B. Lift compara support "
    "observado com o esperado se as compras fossem independentes. Cada par "
    "aparece uma vez, em ordem canônica; confidence é direcional."
)

if affinity.total_pairs == 0:
    st.info(
        "Nenhum par de produtos apareceu junto em pedidos entregues. "
        "Não são geradas associações de um produto para ele mesmo."
    )
else:
    st.subheader("Top pares por co-occurrence")
    cooccurrence_chart = create_bar_chart(
        dataframe=affinity.ranking_by_cooccurrence,
        x_column="pair_label",
        y_column="orders_containing_both",
        title="Pedidos entregues contendo cada par",
        x_axis_title="Par de produtos",
        y_axis_title="Pedidos com ambos",
    )
    render_plotly_chart(
        cooccurrence_chart,
        key="product-affinity-cooccurrence",
        alt="Pares de produtos mais frequentes em pedidos entregues",
    )

    st.subheader("Top pares por lift")
    lift_chart = create_bar_chart(
        dataframe=affinity.ranking_by_lift,
        x_column="pair_label",
        y_column="lift",
        title="Lift das associações entre produtos",
        x_axis_title="Par de produtos",
        y_axis_title="Lift",
        y_hover_format=",.3f",
    )
    render_plotly_chart(
        lift_chart,
        key="product-affinity-lift",
        alt="Pares de produtos ordenados pelo lift mais alto",
    )

    st.subheader("Top associações direcionais por confidence")
    confidence_chart = create_bar_chart(
        dataframe=affinity.ranking_by_confidence,
        x_column="association_label",
        y_column="confidence",
        title="Confidence direcional entre produtos",
        x_axis_title="Associação direcionada",
        y_axis_title="Confidence",
        y_hover_format=".1%",
    )
    confidence_chart.update_yaxes(tickformat=".0%")
    render_plotly_chart(
        confidence_chart,
        key="product-affinity-confidence",
        alt="Associações direcionais com maior confidence",
    )

    st.subheader("Pares e métricas")
    pair_table = affinity.pair_table[
        [
            "rank",
            "product_1",
            "product_2",
            "orders_with_product_1",
            "orders_with_product_2",
            "orders_containing_both",
            "support",
            "confidence_1_to_2",
            "confidence_2_to_1",
            "lift",
        ]
    ].rename(
        columns={
            "rank": "Ranking por co-occurrence",
            "product_1": "Produto A",
            "product_2": "Produto B",
            "orders_with_product_1": "Pedidos com A",
            "orders_with_product_2": "Pedidos com B",
            "orders_containing_both": "Pedidos com ambos",
            "support": "Support",
            "confidence_1_to_2": "Confidence A→B",
            "confidence_2_to_1": "Confidence B→A",
            "lift": "Lift",
        }
    )
    st.dataframe(
        pair_table,
        column_config={
            "Support": st.column_config.NumberColumn(
                "Support",
                format="percent",
            ),
            "Confidence A→B": st.column_config.NumberColumn(
                "Confidence A→B",
                format="percent",
            ),
            "Confidence B→A": st.column_config.NumberColumn(
                "Confidence B→A",
                format="percent",
            ),
            "Lift": st.column_config.NumberColumn(
                "Lift",
                format="%.3f",
            ),
        },
        hide_index=True,
        alt="Métricas de co-occurrence e associação para cada par de produtos",
    )
