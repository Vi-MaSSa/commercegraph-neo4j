"""Reusable Plotly chart builders for analytics DataFrames."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def create_bar_chart(
    dataframe: pd.DataFrame,
    x_column: str,
    y_column: str,
    title: str,
    x_axis_title: str,
    y_axis_title: str,
    y_hover_format: str = ",.0f",
) -> go.Figure:
    """Build a labeled Plotly bar chart from numeric tabular data.

    Args:
        dataframe: DataFrame containing the chart values.
        x_column: Categorical column shown on the horizontal axis.
        y_column: Numeric column shown on the vertical axis.
        title: Chart title.
        x_axis_title: Human-readable horizontal axis title.
        y_axis_title: Human-readable vertical axis title.
        y_hover_format: Python numeric format specification for the tooltip.

    Raises:
        ValueError: If the data is empty, columns are missing, values are null,
            or the vertical-axis column is not numeric.
    """
    missing_columns = [
        column
        for column in (x_column, y_column)
        if column not in dataframe.columns
    ]
    if missing_columns:
        raise ValueError(
            "DataFrame is missing required columns: "
            + ", ".join(missing_columns)
        )
    if dataframe.empty:
        raise ValueError("DataFrame contains no rows to visualize.")
    if not pd.api.types.is_numeric_dtype(dataframe[y_column]):
        raise ValueError(f"Column '{y_column}' must contain numeric values.")
    if dataframe[[x_column, y_column]].isna().any().any():
        raise ValueError("Chart data cannot contain null values.")

    figure = px.bar(
        dataframe,
        x=x_column,
        y=y_column,
        title=title,
        labels={
            x_column: x_axis_title,
            y_column: y_axis_title,
        },
    )
    figure.update_traces(
        hovertemplate=(
            f"{x_axis_title}: %{{x}}<br>"
            f"{y_axis_title}: %{{y:{y_hover_format}}}"
            "<extra></extra>"
        )
    )
    figure.update_layout(
        xaxis_title=x_axis_title,
        yaxis_title=y_axis_title,
        hovermode="closest",
    )
    return figure


def create_scatter_chart(
    dataframe: pd.DataFrame,
    x_column: str,
    y_column: str,
    hover_name_column: str,
    title: str,
    x_axis_title: str,
    y_axis_title: str,
    hover_name_title: str,
) -> go.Figure:
    """Build a labeled Plotly scatter chart from numeric tabular data."""
    required_columns = (x_column, y_column, hover_name_column)
    missing_columns = [
        column for column in required_columns if column not in dataframe.columns
    ]
    if missing_columns:
        raise ValueError(
            "DataFrame is missing required columns: "
            + ", ".join(missing_columns)
        )
    if dataframe.empty:
        raise ValueError("DataFrame contains no rows to visualize.")
    if any(
        not pd.api.types.is_numeric_dtype(dataframe[column])
        for column in (x_column, y_column)
    ):
        raise ValueError("Scatter chart axes must contain numeric values.")
    if dataframe[list(required_columns)].isna().any().any():
        raise ValueError("Chart data cannot contain null values.")

    figure = px.scatter(
        dataframe,
        x=x_column,
        y=y_column,
        hover_name=hover_name_column,
        title=title,
        labels={
            x_column: x_axis_title,
            y_column: y_axis_title,
            hover_name_column: hover_name_title,
        },
    )
    figure.update_traces(
        hovertemplate=(
            f"{hover_name_title}: %{{hovertext}}<br>"
            f"{x_axis_title}: %{{x:,.2f}}<br>"
            f"{y_axis_title}: %{{y:,.2f}}"
            "<extra></extra>"
        )
    )
    figure.update_layout(
        xaxis_title=x_axis_title,
        yaxis_title=y_axis_title,
        hovermode="closest",
    )
    return figure
