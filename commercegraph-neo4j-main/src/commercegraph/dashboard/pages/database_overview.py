"""Database Overview dashboard page."""

import logging

import streamlit as st

from commercegraph.dashboard.components import (
    render_metric_cards,
    render_plotly_chart,
)
from commercegraph.dashboard.data_loader import (
    DashboardDataError,
    DashboardDataLoader,
)
from commercegraph.visualization.charts import create_bar_chart

logger = logging.getLogger(__name__)


def render_database_overview() -> None:
    """Render graph inventory KPIs and interactive distribution charts."""
    st.title("Database Overview")
    st.caption("Visão geral baseada nos arquivos CSV de analytics disponíveis.")

    data_loader = DashboardDataLoader()
    try:
        node_inventory = data_loader.load_node_inventory()
    except FileNotFoundError:
        st.warning(
            "O arquivo `data/analytics/database_inventory.csv` não foi encontrado."
        )
        st.info("Gere o inventário pela camada de analytics e recarregue a página.")
        return
    except DashboardDataError as error:
        logger.error("Node inventory CSV is invalid (%s).", type(error).__name__)
        st.error(f"Não foi possível carregar o inventário de nós: {error}")
        return

    try:
        total_node_count = data_loader.load_total_node_count()
    except DashboardDataError as error:
        logger.error("Total node count CSV is invalid (%s).", type(error).__name__)
        total_node_count = None
        st.warning(
            "A contagem global de nós não está disponível ou é inválida; "
            "o indicador será exibido como N/D."
        )

    try:
        relationship_inventory = data_loader.load_relationship_inventory()
    except DashboardDataError as error:
        logger.error(
            "Relationship inventory CSV is invalid (%s).",
            type(error).__name__,
        )
        relationship_inventory = None
        st.warning(
            "O inventário de relacionamentos não está disponível ou é inválido. "
            "Os indicadores de relacionamentos serão exibidos como N/D."
        )

    relationship_total: str | int = "N/D"
    relationship_type_count: str | int = "N/D"
    relationship_help = (
        "`relationship_inventory.csv` não está disponível em `data/analytics/`."
    )
    if relationship_inventory is not None:
        relationship_total = int(relationship_inventory["relationship_count"].sum())
        relationship_type_count = int(
            relationship_inventory["relationship"].nunique()
        )
        relationship_help = "Derivado do inventário validado de relacionamentos."

    total_node_value: str | int = (
        total_node_count if total_node_count is not None else "N/D"
    )
    total_node_help = (
        "Contagem exata independente dos labels."
        if total_node_count is not None
        else "`database_total_nodes.csv` não está disponível em "
        "`data/analytics/`."
    )
    metrics = [
        (
            "Total de nós",
            total_node_value,
            total_node_help,
        ),
        (
            "Total de relacionamentos",
            relationship_total,
            relationship_help,
        ),
        (
            "Labels",
            int(node_inventory["label"].nunique()),
            "Quantidade de labels presentes no inventário de nós.",
        ),
        (
            "Tipos de relacionamentos",
            relationship_type_count,
            relationship_help,
        ),
    ]
    render_metric_cards(metrics)

    st.subheader("Distribuição de nós por label")
    figure = create_bar_chart(
        dataframe=node_inventory,
        x_column="label",
        y_column="total",
        title="Quantidade de nós por label",
        x_axis_title="Label do nó",
        y_axis_title="Quantidade de nós",
    )
    render_plotly_chart(figure, key="node-inventory-by-label")

    if relationship_inventory is None or total_node_count is None:
        st.info(
            "Para preencher os indicadores indisponíveis, execute "
            "`python scripts/run_analytics.py --overwrite` a partir da raiz "
            "do projeto. Isso atualiza os CSVs analíticos usando consultas "
            "somente leitura."
        )
    if relationship_inventory is not None:
        relationship_counts = (
            relationship_inventory.groupby("relationship", as_index=False).agg(
                {"relationship_count": "sum"}
            )
        )
        st.subheader("Distribuição de relacionamentos por tipo")
        relationship_figure = create_bar_chart(
            dataframe=relationship_counts,
            x_column="relationship",
            y_column="relationship_count",
            title="Quantidade de relacionamentos por tipo",
            x_axis_title="Tipo de relacionamento",
            y_axis_title="Quantidade de relacionamentos",
        )
        render_plotly_chart(
            relationship_figure,
            key="relationship-inventory-by-type",
        )
