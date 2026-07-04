from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .constants import LOAD_COLUMNS


README_ROWS = [
    ["Frame Strength Auto load template"],
    ["Units"],
    ["coordinate", "mm"],
    ["force", "N"],
    ["moment", "Nmm"],
    ["coordinate_system", "global"],
    [],
    ["Rules"],
    ["Each visible non-reserved sheet is one load case."],
    ["Required header order:", ", ".join(LOAD_COLUMNS)],
    ["Use 0 for empty force/moment components. Do not leave required numeric cells blank."],
]


CONFIG_ROWS = [
    ["key", "value"],
    ["load_node_start_id", 1001],
    ["model_node_renumber_start_id", 10000],
    ["rbe2_start_id", 9001001],
    ["load_sid_start", 10001],
    ["spc_id", 1],
    ["coordinate_tolerance", 1.0e-6],
]


EXAMPLE_ROWS = [
    ["P01", "前悬左支点", "Front_L", 1234.5, 567.8, 901.2, 1000, 0, -5000, 0, 20000, 0],
    ["P02", "前悬右支点", "Front_R", 1234.5, -567.8, 901.2, 1000, 0, -5000, 0, 20000, 0],
]


def _style_sheet(ws) -> None:
    ws.freeze_panes = "A2"
    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    widths = {
        "A": 14,
        "B": 18,
        "C": 16,
        "D": 12,
        "E": 12,
        "F": 12,
        "G": 12,
        "H": 12,
        "I": 12,
        "J": 12,
        "K": 12,
        "L": 12,
    }
    for col, width in widths.items():
        ws.column_dimensions[col].width = width
    for col_idx in range(4, 13):
        for cell in ws[get_column_letter(col_idx)][1:]:
            cell.number_format = "0.000"


def create_template(out_path: str | Path) -> Path:
    """Create the standard editable load workbook."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws_readme = wb.active
    ws_readme.title = "_README"
    for row in README_ROWS:
        ws_readme.append(row)
    ws_readme.column_dimensions["A"].width = 34
    ws_readme.column_dimensions["B"].width = 92
    ws_readme["A1"].font = Font(bold=True, size=14)

    ws_config = wb.create_sheet("_CONFIG")
    for row in CONFIG_ROWS:
        ws_config.append(row)
    ws_config.freeze_panes = "A2"
    ws_config.column_dimensions["A"].width = 34
    ws_config.column_dimensions["B"].width = 20
    for cell in ws_config[1]:
        cell.fill = PatternFill("solid", fgColor="D9EAF7")
        cell.font = Font(bold=True)

    ws_case = wb.create_sheet("LC_001_示例工况")
    ws_case.append(LOAD_COLUMNS)
    for row in EXAMPLE_ROWS:
        ws_case.append(row)
    _style_sheet(ws_case)

    wb.save(out)
    return out
