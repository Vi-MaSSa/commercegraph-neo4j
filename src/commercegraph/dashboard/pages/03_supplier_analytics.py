"""Supplier analytics dashboard page."""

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
from commercegraph.dashboard.supplier_analytics import build_supplier_analytics
from commercegraph.visualization.charts import create_bar_chart

logger = logging.getLogger(__name__)

st.title("Supplier Analytics")
st.caption(
    "Cobertura de produtos, dependência de fornecedores e concentração "
    "baseadas nos CSVs de analytics."
)

data_loader = DashboardDataLoader()
supplier_csvs = (
    (
        "coverage",
        "supplier_product_coverage.csv",
        data_loader.load_supplier_product_coverage,
    ),
    (
        "dependency",
        "product_supplier_dependency.csv",
        data_loader.load_product_supplier_dependency,
    ),
    (
        "concentration",
        "supplier_concentration.csv",
        data_loader.load_supplier_concentration,
    ),
    ("hhi", "supplier_hhi.csv", data_loader.load_supplier_hhi),
)
loaded_data = {}
unavailable_files = []
for key, filename, load_csv in supplier_csvs:
    try:
        loaded_data[key] = load_csv()
    except DashboardDataError as error:
        logger.error(
            "Supplier analytics CSV '%s' is invalid (%s).",
            filename,
            type(error).__name__,
        )
        loaded_data[key] = None
        unavailable_files.append(f"{filename} (inválido)")
    if loaded_data[key] is None and not any(
        filename in unavailable for unavailable in unavailable_files
    ):
        unavailable_files.append(filename)

if unavailable_files:
    st.warning(
        "Alguns indicadores podem estar indisponíveis. Arquivos ausentes ou "
        "inválidos: " + ", ".join(unavailable_files)
    )
    st.info(
        "Gere os resultados executando `python scripts/run_supplier_analytics.py` "
        "na raiz do projeto."
    )

try:
    supplier_data = build_supplier_analytics(
        coverage=loaded_data["coverage"],
        dependency=loaded_data["dependency"],
        concentration=loaded_data["concentration"],
        hhi=loaded_data["hhi"],
    )
except (TypeError, ValueError) as error:
    logger.error(
        "Supplier analytics CSVs are inconsistent (%s).",
        type(error).__name__,
    )
    st.error(f"Os CSVs de fornecedores não são consistentes: {error}")
    st.stop()

render_metric_cards(
    [
        (
            "Total de fornecedores",
            supplier_data.total_suppliers
            if supplier_data.total_suppliers is not None
            else "N/D",
            "Inclui fornecedores sem produtos associados, conforme o inventário.",
        ),
        (
            "Total de produtos",
            supplier_data.total_products
            if supplier_data.total_products is not None
            else "N/D",
            "Quantidade de produtos analisados.",
        ),
        (
            "Produtos sem fornecedor",
            supplier_data.products_without_supplier
            if supplier_data.products_without_supplier is not None
            else "N/D",
            "Produtos classificados como NO_SUPPLIER.",
        ),
    ]
)
render_metric_cards(
    [
        (
            "Produtos com fornecedor único",
            supplier_data.products_with_single_supplier
            if supplier_data.products_with_single_supplier is not None
            else "N/D",
            "Produtos classificados como SINGLE_SUPPLIER.",
        ),
        (
            "Produtos com múltiplos fornecedores",
            supplier_data.products_with_multiple_suppliers
            if supplier_data.products_with_multiple_suppliers is not None
            else "N/D",
            "Produtos classificados como MULTIPLE_SUPPLIERS.",
        ),
        (
            "HHI",
            f"{supplier_data.hhi_index:,.2f}"
            if supplier_data.hhi_index is not None
            else "N/D",
            "Índice de concentração informado pela consulta Cypher.",
        ),
    ]
)

if supplier_data.hhi_index is not None:
    st.subheader("Indicador de concentração (HHI)")
    st.progress(
        supplier_data.hhi_index / 10000,
        text=f"HHI {supplier_data.hhi_index:,.2f} / 10.000",
    )
    st.caption("Classificação da concentração")
    st.badge(supplier_data.concentration_level or "N/D")
    st.caption(
        "O HHI usa a escala de 0 a 10.000; os limites de classificação são "
        "os definidos na consulta Cypher existente."
    )

st.subheader("Ranking de fornecedores por produtos atendidos")
if supplier_data.supplier_ranking is None:
    st.info("O ranking não está disponível sem o CSV de cobertura.")
else:
    ranking_chart = create_bar_chart(
        dataframe=supplier_data.supplier_ranking.head(10),
        x_column="supplier_id",
        y_column="supplied_products",
        title="Produtos atendidos por fornecedor",
        x_axis_title="Supplier ID",
        y_axis_title="Quantidade de produtos",
    )
    render_plotly_chart(
        ranking_chart,
        key="supplier-product-ranking",
        alt="Ranking dos dez fornecedores com maior cobertura de produtos",
    )

st.subheader("Participação nas associações de produtos")
if supplier_data.supplier_participation is None:
    st.info("A participação não está disponível sem o CSV de concentração.")
else:
    participation_chart = create_bar_chart(
        dataframe=supplier_data.supplier_participation,
        x_column="supplier_id",
        y_column="supplier_share_percentage",
        title="Participação de cada fornecedor nas associações",
        x_axis_title="Supplier ID",
        y_axis_title="Participação (%)",
        y_hover_format=".2f",
    )
    render_plotly_chart(
        participation_chart,
        key="supplier-product-participation",
        alt="Participação percentual de cada fornecedor nas associações de produtos",
    )

st.subheader("Distribuição de produtos por número de fornecedores")
if supplier_data.product_dependency_distribution is None:
    st.info("A distribuição não está disponível sem o CSV de dependência.")
else:
    dependency_chart = create_bar_chart(
        dataframe=supplier_data.product_dependency_distribution,
        x_column="supplier_count",
        y_column="product_count",
        title="Produtos por quantidade de fornecedores",
        x_axis_title="Número de fornecedores",
        y_axis_title="Quantidade de produtos",
    )
    dependency_chart.update_xaxes(type="category")
    render_plotly_chart(
        dependency_chart,
        key="product-supplier-dependency",
        alt="Quantidade de produtos por número de fornecedores associados",
    )

st.subheader("Fornecedores")
if supplier_data.supplier_table is None:
    st.info("A tabela de fornecedores não está disponível sem o CSV de cobertura.")
else:
    supplier_table = supplier_data.supplier_table.rename(
        columns={
            "supplier_id": "Supplier ID",
            "supplied_products": "Quantidade de produtos",
            "supplier_share_percentage": "Participação (%)",
            "ranking": "Ranking",
        }
    )
    st.dataframe(
        supplier_table,
        column_config={
            "Participação (%)": st.column_config.NumberColumn(
                "Participação (%)",
                format="%.2f%%",
            ),
        },
        hide_index=True,
        alt="Cobertura, participação e ranking de cada fornecedor",
    )
