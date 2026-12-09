"""Product analytics dashboard page."""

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
from commercegraph.dashboard.product_analytics import build_product_analytics
from commercegraph.visualization.charts import (
    create_bar_chart,
    create_scatter_chart,
)

logger = logging.getLogger(__name__)

st.title("Product Analytics")
st.caption(
    "Desempenho do catálogo calculado exclusivamente com pedidos entregues."
)

data_loader = DashboardDataLoader()
try:
    product_performance = data_loader.load_product_performance()
except DashboardDataError as error:
    logger.error("Product performance CSV is invalid (%s).", type(error).__name__)
    st.error(f"Não foi possível carregar os dados de produtos: {error}")
    st.stop()

if product_performance is None:
    st.warning(
        "Os dados de produtos ainda não foram extraídos. Execute "
        "`python scripts/run_product_analytics.py` na raiz do projeto."
    )
    st.stop()

try:
    metrics = build_product_analytics(product_performance)
except (TypeError, ValueError) as error:
    logger.error("Product performance data is invalid (%s).", type(error).__name__)
    st.error(f"Não foi possível calcular os indicadores de produtos: {error}")
    st.stop()

render_metric_cards(
    [
        ("Total de produtos", metrics.total_products, "Produtos do catálogo."),
        (
            "Produtos com vendas entregues",
            metrics.products_with_delivered_sales,
            "Produtos associados a pelo menos um pedido entregue.",
        ),
        (
            "Produtos sem vendas entregues",
            metrics.products_without_delivered_sales,
            "Produtos sem associação a pedidos entregues.",
        ),
    ]
)
render_metric_cards(
    [
        (
            "Unidades vendidas",
            metrics.total_units_sold,
            "Soma das quantidades em itens de pedidos entregues.",
        ),
        (
            "Valor entregue dos produtos",
            f"{metrics.delivered_order_value:,.2f}",
            "Soma de quantity × CONTAINS.unit_price em pedidos entregues.",
        ),
        (
            "Preço médio efetivo por unidade",
            (
                f"{metrics.average_effective_unit_price:,.2f}"
                if metrics.average_effective_unit_price is not None
                else "N/D"
            ),
            "Valor dos itens entregues dividido pelo total de unidades entregues.",
        ),
    ]
)
st.caption(
    "Product.price representa o preço cadastrado no catálogo; "
    "CONTAINS.unit_price representa o preço registrado na transação. "
    "Os valores são transacionais, não receita líquida; a moeda não é "
    "especificada pela consulta."
)

st.subheader("Top 10 produtos por valor de pedidos entregues")
if metrics.ranking_by_value.empty:
    st.info("Nenhum produto possui pedidos entregues para compor o ranking.")
else:
    value_chart = create_bar_chart(
        dataframe=metrics.ranking_by_value,
        x_column="product_id",
        y_column="delivered_order_value",
        title="Valor associado a pedidos entregues por produto",
        x_axis_title="Product ID",
        y_axis_title="Valor entregue",
        y_hover_format=",.2f",
    )
    render_plotly_chart(
        value_chart,
        key="product-delivered-value-ranking",
        alt="Dez produtos com maior valor associado a pedidos entregues",
    )

st.subheader("Top 10 produtos por unidades vendidas")
if metrics.ranking_by_units.empty:
    st.info("Nenhum produto possui unidades entregues para compor o ranking.")
else:
    units_chart = create_bar_chart(
        dataframe=metrics.ranking_by_units,
        x_column="product_id",
        y_column="units_sold",
        title="Unidades vendidas por produto em pedidos entregues",
        x_axis_title="Product ID",
        y_axis_title="Unidades vendidas",
    )
    render_plotly_chart(
        units_chart,
        key="product-units-ranking",
        alt="Dez produtos com maior quantidade de unidades em pedidos entregues",
    )

st.subheader("Preço cadastrado e preço médio efetivo")
if metrics.price_comparison.empty:
    st.info(
        "A comparação não está disponível: são necessários produtos com "
        "vendas entregues e preço cadastrado."
    )
else:
    price_chart = create_scatter_chart(
        dataframe=metrics.price_comparison,
        x_column="current_product_price",
        y_column="average_unit_sale_price",
        hover_name_column="product_id",
        title="Preço de catálogo versus preço médio nas transações entregues",
        x_axis_title="Preço cadastrado (Product.price)",
        y_axis_title="Preço médio efetivo (CONTAINS.unit_price)",
        hover_name_title="Product ID",
    )
    render_plotly_chart(
        price_chart,
        key="product-price-comparison",
        alt=(
            "Comparação entre o preço cadastrado e o preço médio efetivo "
            "por produto com vendas entregues"
        ),
    )

st.subheader("Detalhamento dos produtos")
product_table = metrics.product_table.rename(
    columns={
        "product_id": "Product ID",
        "current_product_price": "Preço cadastrado (Product.price)",
        "delivered_orders": "Pedidos entregues",
        "units_sold": "Unidades vendidas",
        "delivered_order_value": "Valor associado a pedidos entregues",
        "average_unit_sale_price": (
            "Preço médio efetivo (CONTAINS.unit_price)"
        ),
    }
)
st.dataframe(
    product_table,
    column_config={
        "Preço cadastrado (Product.price)": st.column_config.NumberColumn(
            "Preço cadastrado (Product.price)",
            format="localized",
        ),
        "Valor associado a pedidos entregues": st.column_config.NumberColumn(
            "Valor associado a pedidos entregues",
            format="localized",
        ),
        "Preço médio efetivo (CONTAINS.unit_price)": (
            st.column_config.NumberColumn(
                "Preço médio efetivo (CONTAINS.unit_price)",
                format="localized",
            )
        ),
    },
    hide_index=True,
    alt="Produtos com preços de catálogo e valores efetivos em pedidos entregues",
)
