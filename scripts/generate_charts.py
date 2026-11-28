"""Generate static HTML charts from exported analytics CSV files."""

import logging
import sys
from pathlib import Path
from time import perf_counter

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = PROJECT_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from commercegraph.visualization.charts import create_bar_chart  # noqa: E402

logger = logging.getLogger(__name__)
CSV_PATH = PROJECT_ROOT / "data" / "analytics" / "database_inventory.csv"
OUTPUT_PATH = PROJECT_ROOT / "reports" / "figures" / "node_inventory.html"


def main() -> int:
    """Read the node inventory CSV and write an HTML bar chart."""
    started_at = perf_counter()
    try:
        dataframe = pd.read_csv(CSV_PATH, encoding="utf-8")
        figure = create_bar_chart(
            dataframe=dataframe,
            x_column="label",
            y_column="total",
            title="Quantidade de nós por label",
            x_axis_title="Label do nó",
            y_axis_title="Quantidade de nós",
        )
        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        figure.write_html(
            OUTPUT_PATH,
            full_html=True,
            include_plotlyjs=True,
        )
    except (
        OSError,
        TypeError,
        ValueError,
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
    ) as error:
        logger.error(
            "Chart generation from '%s' failed (%s).",
            CSV_PATH.name,
            type(error).__name__,
        )
        return 1

    duration = perf_counter() - started_at
    logger.info(
        "Generated '%s' from %d records in %.3f seconds.",
        OUTPUT_PATH.name,
        len(dataframe),
        duration,
    )
    print(f"HTML chart: {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    raise SystemExit(main())
