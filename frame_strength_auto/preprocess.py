from __future__ import annotations

import csv
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from .config import load_config
from .constants import LOAD_COLUMNS, LOAD_POINT_COLUMNS, NORMALIZED_CASE_COLUMNS, RESERVED_SHEETS
from .validate import (
    PointDefinition,
    ValidationError,
    assert_point_consistency,
    is_blank,
    number_value,
    text_value,
    validate_case_sheet_name,
    validate_header,
)


def _row_is_empty(values: tuple[Any, ...]) -> bool:
    return all(is_blank(value) for value in values[: len(LOAD_COLUMNS)])


def preprocess_workbook(
    xlsx_path: str | Path,
    out_dir: str | Path,
    config_path: str | Path | Mapping[str, Any] | None = None,
) -> dict[str, Path]:
    """Validate a standard workbook and emit CSV files for Tcl and FEM generation."""
    xlsx = Path(xlsx_path)
    if not xlsx.exists():
        raise FileNotFoundError(f"Input workbook does not exist: {xlsx}")

    config = load_config(config_path)
    tolerance = float(config["validation"]["coordinate_tolerance"])
    load_node_start_id = int(config["ids"]["load_node_start_id"])

    wb = load_workbook(xlsx, data_only=True)
    case_sheets = [
        ws for ws in wb.worksheets if ws.sheet_state == "visible" and ws.title not in RESERVED_SHEETS
    ]
    if not case_sheets:
        raise ValidationError("[ERROR] Workbook must contain at least one visible load-case sheet.")

    point_defs: dict[str, PointDefinition] = {}
    case_rows: list[dict[str, Any]] = []
    load_point_rows: list[dict[str, Any]] = []

    for case_index, ws in enumerate(case_sheets, start=1):
        validate_case_sheet_name(ws.title)
        validate_header([cell.value for cell in ws[1]], sheet=ws.title)

        seen_in_sheet: set[str] = set()
        data_count = 0
        for row_index, values in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if _row_is_empty(values):
                continue
            data_count += 1
            row = dict(zip(LOAD_COLUMNS, values[: len(LOAD_COLUMNS)]))

            point_key = text_value(row["point_key"])
            if not point_key:
                raise ValidationError(f"[ERROR] Sheet '{ws.title}', row {row_index}, field 'point_key' is empty.")
            if point_key in seen_in_sheet:
                raise ValidationError(
                    f"[ERROR] Sheet '{ws.title}', row {row_index}, point_key '{point_key}' is duplicated."
                )
            seen_in_sheet.add(point_key)

            name_cn = text_value(row["name_cn"])
            if not name_cn:
                raise ValidationError(f"[ERROR] Sheet '{ws.title}', row {row_index}, field 'name_cn' is empty.")
            name_en = text_value(row["name_en"])
            x = number_value(row["x"], sheet=ws.title, row=row_index, field="x")
            y = number_value(row["y"], sheet=ws.title, row=row_index, field="y")
            z = number_value(row["z"], sheet=ws.title, row=row_index, field="z")
            fx = number_value(row["fx"], sheet=ws.title, row=row_index, field="fx")
            fy = number_value(row["fy"], sheet=ws.title, row=row_index, field="fy")
            fz = number_value(row["fz"], sheet=ws.title, row=row_index, field="fz")
            mx = number_value(row["mx"], sheet=ws.title, row=row_index, field="mx")
            my = number_value(row["my"], sheet=ws.title, row=row_index, field="my")
            mz = number_value(row["mz"], sheet=ws.title, row=row_index, field="mz")

            assert_point_consistency(
                point_defs,
                point_key,
                name_cn,
                name_en,
                x,
                y,
                z,
                sheet=ws.title,
                row=row_index,
                tolerance=tolerance,
            )
            if point_key not in point_defs:
                point_defs[point_key] = PointDefinition(
                    point_key=point_key,
                    name_cn=name_cn,
                    name_en=name_en,
                    x=x,
                    y=y,
                    z=z,
                    first_sheet=ws.title,
                    first_row=row_index,
                )

            case_rows.append(
                {
                    "case_index": case_index,
                    "case_name": ws.title,
                    "point_key": point_key,
                    "fx": fx,
                    "fy": fy,
                    "fz": fz,
                    "mx": mx,
                    "my": my,
                    "mz": mz,
                }
            )
            load_point_rows.append(
                {
                    "case_index": case_index,
                    "case_name": ws.title,
                    "point_index": len(load_point_rows) + 1,
                    "point_key": point_key,
                    "name_cn": name_cn,
                    "name_en": name_en,
                    "x": x,
                    "y": y,
                    "z": z,
                    "target_node_id": load_node_start_id + len(load_point_rows),
                }
            )

        if data_count == 0:
            raise ValidationError(f"[ERROR] Sheet '{ws.title}' is an empty load-case sheet.")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    load_points_path = out / "load_points_for_hm.csv"
    normalized_path = out / "load_cases_normalized.csv"

    with load_points_path.open("w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=LOAD_POINT_COLUMNS)
        writer.writeheader()
        writer.writerows(load_point_rows)

    with normalized_path.open("w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=NORMALIZED_CASE_COLUMNS)
        writer.writeheader()
        writer.writerows(case_rows)

    return {
        "load_points_for_hm": load_points_path,
        "load_cases_normalized": normalized_path,
    }
