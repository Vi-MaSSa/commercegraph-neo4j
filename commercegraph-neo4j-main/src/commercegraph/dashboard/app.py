"""Streamlit entry point for the CommerceGraph dashboard."""

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.dashboard.pages.database_overview import (  # noqa: E402
    render_database_overview,
)

st.set_page_config(
    page_title="CommerceGraph | Database Overview",
    layout="wide",
    initial_sidebar_state="expanded",
)

overview_page = st.Page(
    render_database_overview,
    title="Database Overview",
    icon=":material/storage:",
    default=True,
)
customer_analytics_page = st.Page(
    str(Path(__file__).resolve().parent / "pages" / "02_customer_analytics.py"),
    title="Customer Analytics",
    icon=":material/groups:",
    help=(
        "Comportamento de compra, segmentação e ranking de clientes com "
        "base nos CSVs de analytics."
    ),
)
supplier_analytics_page = st.Page(
    str(Path(__file__).resolve().parent / "pages" / "03_supplier_analytics.py"),
    title="Supplier Analytics",
    icon=":material/local_shipping:",
    help=(
        "Cobertura de fornecedores, dependência de produtos e concentração "
        "do fornecimento com base nos CSVs de analytics."
    ),
)
product_analytics_page = st.Page(
    str(Path(__file__).resolve().parent / "pages" / "04_product_analytics.py"),
    title="Product Analytics",
    icon=":material/category:",
    help=(
        "Desempenho de produtos com base em pedidos entregues e nos preços "
        "do catálogo e das transações."
    ),
)
product_affinity_page = st.Page(
    str(Path(__file__).resolve().parent / "pages" / "05_product_affinity.py"),
    title="Product Affinity",
    icon=":material/compare_arrows:",
    help=(
        "Pares de produtos comprados juntos em pedidos entregues. Compare "
        "co-occurrence, support, confidence direcional e lift."
    ),
)
product_recommendations_page = st.Page(
    str(
        Path(__file__).resolve().parent
        / "pages"
        / "06_product_recommendations.py"
    ),
    title="Product Recommendations",
    icon=":material/recommend:",
    help=(
        "Recomenda produtos ainda não comprados usando o histórico delivered "
        "do cliente e associações de co-compra."
    ),
)
selected_page = st.navigation(
    [
        overview_page,
        customer_analytics_page,
        supplier_analytics_page,
        product_analytics_page,
        product_affinity_page,
        product_recommendations_page,
    ],
    position="hidden",
)
with st.sidebar:
    st.title("CommerceGraph")
    st.caption("Analytics dashboard")
    st.page_link(
        overview_page,
        label="Database Overview",
        icon=":material/storage:",
    )
    st.page_link(
        customer_analytics_page,
        label="Customer Analytics",
        icon=":material/groups:",
    )
    st.page_link(
        supplier_analytics_page,
        label="Supplier Analytics",
        icon=":material/local_shipping:",
    )
    st.page_link(
        product_analytics_page,
        label="Product Analytics",
        icon=":material/category:",
    )
    st.page_link(
        product_affinity_page,
        label="Product Affinity",
        icon=":material/compare_arrows:",
    )
    st.page_link(
        product_recommendations_page,
        label="Product Recommendations",
        icon=":material/recommend:",
    )
selected_page.run()
