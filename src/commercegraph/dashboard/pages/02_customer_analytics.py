"""Customer behavior analytics dashboard page."""

import logging

import streamlit as st

from commercegraph.dashboard.components import (
    render_metric_cards,
    render_plotly_chart,
)
from commercegraph.dashboard.customer_analytics import (
    build_customer_behavior_metrics,
    build_segment_distribution,
)
from commercegraph.dashboard.data_loader import (
    DashboardDataError,
    DashboardDataLoader,
)
from commercegraph.visualization.charts import create_bar_chart

logger = logging.getLogger(__name__)

st.title("Customer Analytics")
st.caption("Comportamento de compra e segmentação com base nos CSVs de analytics.")

data_loader = DashboardDataLoader()
try:
    purchase_behavior = data_loader.load_customer_purchase_behavior()
except DashboardDataError as error:
    logger.error("Customer behavior CSV is invalid (%s).", type(error).__name__)
    st.error(f"Não foi possível carregar o comportamento dos clientes: {error}")
    st.stop()

if purchase_behavior is None:
    st.warning(
        "Os dados de comportamento dos clientes ainda não foram extraídos. "
        "Execute `python scripts/run_customer_analytics.py` na raiz do projeto."
    )
    st.stop()

try:
    metrics = build_customer_behavior_metrics(purchase_behavior)
except (TypeError, ValueError) as error:
    logger.error("Customer behavior data is invalid (%s).", type(error).__name__)
    st.error(f"Não foi possível calcular os indicadores de clientes: {error}")
    st.stop()

render_metric_cards(
    [
        ("Total de clientes", metrics.total_customers, None),
        ("Clientes com pedidos", metrics.customers_with_orders, None),
        ("Total de pedidos", metrics.total_orders, None),
    ]
)
render_metric_cards(
    [
        (
            "Valor bruto dos pedidos",
            f"{metrics.gross_order_value:,.2f}",
            "Soma de quantity × unit_price para todos os pedidos, "
            "sem deduzir cancelamentos.",
        ),
        (
            "Valor dos pedidos entregues",
            f"{metrics.delivered_order_value:,.2f}",
            "Considera somente pedidos com status delivered.",
        ),
        (
            "Ticket médio dos pedidos entregues",
            (
                f"{metrics.average_delivered_order_value:,.2f}"
                if metrics.average_delivered_order_value is not None
                else "N/D"
            ),
            "Valor entregue total dividido pela quantidade de pedidos entregues.",
        ),
    ]
)
st.caption(
    "Os valores são calculados com quantity × unit_price; a consulta não "
    "especifica a moeda."
)

try:
    segmentation = data_loader.load_customer_segmentation()
except DashboardDataError as error:
    logger.error("Customer segmentation CSV is invalid (%s).", type(error).__name__)
    segmentation = None
    st.warning(
        "O CSV de segmentação está inválido; a distribuição por segmento "
        "não estará disponível."
    )

st.subheader("Distribuição por segmento")
if segmentation is None:
    st.info(
        "O arquivo `data/analytics/customer_segmentation.csv` não está "
        "disponível. Execute a extração de customer analytics."
    )
else:
    try:
        segment_distribution = build_segment_distribution(
            segmentation,
            purchase_behavior,
        )
    except (TypeError, ValueError) as error:
        logger.error(
            "Customer segmentation data is invalid (%s).",
            type(error).__name__,
        )
        st.warning(f"Não foi possível exibir os segmentos: {error}")
    else:
        if segment_distribution.empty:
            st.info("Não há clientes segmentados para exibir.")
        else:
            segment_figure = create_bar_chart(
                dataframe=segment_distribution,
                x_column="customer_segment",
                y_column="customer_count",
                title="Quantidade de clientes por segmento",
                x_axis_title="Segmento",
                y_axis_title="Quantidade de clientes",
            )
            render_plotly_chart(
                segment_figure,
                key="customer-segment-distribution",
            )

st.subheader("Ranking de clientes por valor de pedidos entregues")
if metrics.ranking.empty:
    st.info("Nenhum cliente possui pedidos entregues para compor o ranking.")
else:
    ranking_table = metrics.ranking.rename(
        columns={
            "rank": "Posição",
            "customer_id": "Cliente",
            "delivered_orders": "Pedidos entregues",
            "delivered_order_value": "Valor entregue",
        }
    )
    st.dataframe(
        ranking_table,
        column_config={
            "Valor entregue": st.column_config.NumberColumn(
                "Valor entregue",
                format="localized",
            ),
        },
        hide_index=True,
        alt="Clientes ordenados pelo valor de pedidos entregues",
    )
