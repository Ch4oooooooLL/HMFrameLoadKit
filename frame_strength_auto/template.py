from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .config import load_config
from .constants import LOAD_COLUMNS


README_ROWS = [
    ["车架载荷模板"],
    ["单位"],
    ["coordinate", "{coordinate}"],
    ["force", "{force}"],
    ["moment", "{moment}"],
    ["coordinate_system", "{coordinate_system}"],
    [],
    ["填写规则"],
    ["每个可见且非保留的工作表代表一个载荷工况。"],
    ["表头顺序必须为：", ", ".join(LOAD_COLUMNS)],
    ["无载荷的力或力矩分量请填 0，不要留空必填数字单元格。"],
]


EXAMPLE_ROWS = [
    ["P01", "前悬左支点", "Front_L", 1234.5, 567.8, 901.2, 1000, 0, -5000, 0, 20000, 0],
    ["P02", "前悬右支点", "Front_R", 1234.5, -567.8, 901.2, 1000, 0, -5000, 0, 20000, 0],
]


def _readme_rows(config: dict[str, Any]) -> list[list[Any]]:
    units = config["units"]
    rows: list[list[Any]] = []
    for row in README_ROWS:
        rows.append([str(value).format(**units) if isinstance(value, str) else value for value in row])
    return rows


def _config_rows(config: dict[str, Any]) -> list[list[Any]]:
    return [
        ["key", "value"],
        ["load_node_start_id", config["ids"]["load_node_start_id"]],
        ["model_node_renumber_start_id", config["ids"]["model_node_renumber_start_id"]],
        ["rbe2_start_id", config["ids"]["rbe2_start_id"]],
        ["load_sid_start", config["ids"]["load_sid_start"]],
        ["spc_id", config["solver"]["spc_id"]],
        ["cid", config["solver"]["cid"]],
        ["coordinate_tolerance", config["validation"]["coordinate_tolerance"]],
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


def create_template(out_path: str | Path, config_source: str | Path | Mapping[str, Any] | None = None) -> Path:
    """Create the standard editable load workbook."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    config = load_config(config_source)

    wb = Workbook()
    ws_readme = wb.active
    ws_readme.title = "_README"
    for row in _readme_rows(config):
        ws_readme.append(row)
    ws_readme.column_dimensions["A"].width = 34
    ws_readme.column_dimensions["B"].width = 92
    ws_readme["A1"].font = Font(bold=True, size=14)

    ws_config = wb.create_sheet("_CONFIG")
    for row in _config_rows(config):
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
