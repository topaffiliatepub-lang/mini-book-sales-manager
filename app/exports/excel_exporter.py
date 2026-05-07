from __future__ import annotations

from io import BytesIO
from typing import Any

import pandas as pd
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter


REQUIRED_SHEETS: tuple[str, ...] = (
    "orders",
    "order_items",
    "customers",
    "books",
)


def _get_rows(export_data: dict[str, Any], sheet_name: str) -> list[dict[str, Any]]:
    rows = export_data.get(sheet_name, [])

    if rows is None:
        return []

    return list(rows)


def _autosize_worksheet_columns(worksheet: Any) -> None:
    """
    Auto-size Excel columns based on cell values.
    """
    for column_cells in worksheet.columns:
        max_length = 0
        column_index = column_cells[0].column
        column_letter = get_column_letter(column_index)

        for cell in column_cells:
            if cell.value is None:
                continue

            value_length = len(str(cell.value))
            if value_length > max_length:
                max_length = value_length

        worksheet.column_dimensions[column_letter].width = min(max_length + 2, 40)


def _style_header_row(worksheet: Any) -> None:
    """
    Make first row bold and freeze it.
    """
    worksheet.freeze_panes = "A2"

    for cell in worksheet[1]:
        cell.font = Font(bold=True)


def _write_sheet(
    *,
    writer: pd.ExcelWriter,
    sheet_name: str,
    rows: list[dict[str, Any]],
) -> None:
    """
    Write one sheet to the Excel writer.
    """
    dataframe = pd.DataFrame(rows)

    dataframe.to_excel(
        writer,
        sheet_name=sheet_name,
        index=False,
    )

    worksheet = writer.sheets[sheet_name]

    if not dataframe.empty:
        _style_header_row(worksheet)
        _autosize_worksheet_columns(worksheet)


def create_excel_file(export_data: dict[str, Any]) -> BytesIO:
    """
    Create an Excel file in memory.

    Args:
        export_data:
            {
                "orders": list[dict],
                "order_items": list[dict],
                "customers": list[dict],
                "books": list[dict],
            }

    Returns:
        BytesIO containing an .xlsx file.

    Sheet order:
        1. orders
        2. order_items
        3. customers
        4. books
    """
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for sheet_name in REQUIRED_SHEETS:
            rows = _get_rows(export_data, sheet_name)

            _write_sheet(
                writer=writer,
                sheet_name=sheet_name,
                rows=rows,
            )

    output.seek(0)

    return output