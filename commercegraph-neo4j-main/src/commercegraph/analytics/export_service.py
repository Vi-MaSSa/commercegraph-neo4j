"""Export analytics DataFrames to CSV files."""

import logging
from pathlib import Path
from time import perf_counter

import pandas as pd

logger = logging.getLogger(__name__)


class AnalyticsExportService:
    """Write DataFrames to the project's analytics output directory."""

    def __init__(self, output_dir: Path | None = None) -> None:
        """Create an exporter targeting ``data/analytics`` by default.

        Args:
            output_dir: Optional alternate output directory.
        """
        default_dir = Path(__file__).resolve().parents[3] / "data" / "analytics"
        self._output_dir = (output_dir or default_dir).resolve()

    def export(
        self,
        dataframe: pd.DataFrame,
        filename: str | Path,
        overwrite: bool = False,
    ) -> Path:
        """Write a DataFrame as UTF-8 CSV without its index.

        The default uses exclusive file creation and raises ``FileExistsError``
        when the target already exists. Set ``overwrite=True`` to replace it.

        Args:
            dataframe: Analytics results to export.
            filename: CSV filename, without directory components.
            overwrite: Explicitly allow replacing an existing file.

        Returns:
            The absolute path of the exported CSV file.

        Raises:
            FileExistsError: If the target exists and overwrite is disabled.
            OSError: If the directory or CSV cannot be written.
            TypeError: If the filename or DataFrame cannot be processed.
            ValueError: If the filename is invalid.
        """
        started_at = perf_counter()
        file_name = Path(filename).name
        try:
            output_path = self._get_output_path(filename)
            self._output_dir.mkdir(parents=True, exist_ok=True)
            dataframe.to_csv(
                output_path,
                encoding="utf-8",
                index=False,
                mode="w" if overwrite else "x",
            )
        except (OSError, TypeError, ValueError) as error:
            duration = perf_counter() - started_at
            logger.error(
                "CSV export '%s' failed after %.3f seconds (%s).",
                file_name,
                duration,
                type(error).__name__,
            )
            raise

        duration = perf_counter() - started_at
        logger.info(
            "Exported '%s' with %d records in %.3f seconds.",
            output_path.name,
            len(dataframe),
            duration,
        )
        return output_path

    def _get_output_path(self, filename: str | Path) -> Path:
        path = Path(filename)
        if (
            path.is_absolute()
            or path.drive
            or path.parent != Path(".")
            or path.suffix.lower() != ".csv"
        ):
            raise ValueError(
                "Output filename must be a plain filename with a .csv extension."
            )
        return self._output_dir / path.name
