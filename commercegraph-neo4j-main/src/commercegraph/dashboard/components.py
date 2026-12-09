"""Reusable Streamlit components for dashboard metrics and charts."""

from typing import Sequence

import plotly.graph_objects as go
import streamlit as st

Metric = tuple[str, str | int, str | None]


def render_metric_cards(metrics: Sequence[Metric]) -> None:
    """Render a row of reusable Streamlit metric cards."""
    columns = st.columns(len(metrics))
    for column, (label, value, help_text) in zip(columns, metrics):
        with column:
            st.metric(label=label, value=value, help=help_text)


def render_plotly_chart(
    figure: go.Figure,
    key: str,
    alt: str | None = None,
) -> None:
    """Render an interactive Plotly figure using the available page width."""
    st.plotly_chart(figure, width="stretch", key=key, alt=alt)
