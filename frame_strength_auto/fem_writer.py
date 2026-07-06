from __future__ import annotations

import csv
import math
import os
import re
from collections.abc import Mapping
from collections import OrderedDict
from pathlib import Path
from typing import Any

from .config import load_config
from .constants import LEGACY_MAPPING_COLUMNS, MAPPING_COLUMNS, NORMALIZED_CASE_COLUMNS
from .validate import ValidationError, has_nonzero_vector, text_value


def _read_csv(path: Path, expected_columns: list[str]) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Required input file does not exist: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as fp:
        reader = csv.DictReader(fp)
        if reader.fieldnames != expected_columns:
            raise ValidationError(
                f"[ERROR] CSV header mismatch in {path}. Expected {expected_columns}, got {reader.fieldnames}."
            )
        return list(reader)


def _read_mapping_csv(path: Path) -> tuple[list[dict[str, str]], bool]:
    if not path.exists():
        raise FileNotFoundError(f"Required input file does not exist: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as fp:
        reader = csv.DictReader(fp)
        if reader.fieldnames == MAPPING_COLUMNS:
            return list(reader), True
        if reader.fieldnames == LEGACY_MAPPING_COLUMNS:
            return list(reader), False
        raise ValidationError(
            f"[ERROR] CSV header mismatch in {path}. Expected {MAPPING_COLUMNS} "
            f"or {LEGACY_MAPPING_COLUMNS}, got {reader.fieldnames}."
        )


def _float_field(row: dict[str, str], field: str, *, source: str) -> float:
    try:
        value = float(row[field])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationError(f"[ERROR] {source}, field '{field}' must be numeric, got {row.get(field)!r}.") from exc
    if not math.isfinite(value):
        raise ValidationError(f"[ERROR] {source}, field '{field}' must be finite, got {row.get(field)!r}.")
    return value


def _int_field(row: dict[str, str], field: str, *, source: str) -> int:
    try:
        return int(str(row[field]).strip())
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationError(f"[ERROR] {source}, field '{field}' must be an integer, got {row.get(field)!r}.") from exc


def _check_model_is_bulk_include(model_path: Path) -> None:
    if not model_path.exists():
        raise FileNotFoundError(f"Model file does not exist: {model_path}")
    text = model_path.read_text(encoding="utf-8", errors="ignore")
    markers = []
    for marker in ("CEND", "BEGIN BULK", "ENDDATA"):
        if re.search(rf"(?im)^\s*{re.escape(marker)}\b", text):
            markers.append(marker)
    if markers:
        raise ValidationError(
            "[ERROR] model.fem appears to be a complete deck because it contains "
            f"{', '.join(markers)}. Re-export a bulk-data include without CEND, BEGIN BULK, or ENDDATA "
            "to avoid nested deck risk."
        )


def _format_float(value: float) -> str:
    if abs(value) < 1.0e-12:
        value = 0.0
    return f"{value:.10g}"


def _vector_card(card: str, sid: int, gid: int, cid: int, vector: tuple[float, float, float]) -> str:
    magnitude = math.sqrt(sum(value * value for value in vector))
    if magnitude <= 1.0e-12:
        raise ValueError("zero vector does not produce a load card")
    direction = tuple(value / magnitude for value in vector)
    fields = [card, sid, gid, cid, magnitude, *direction]
    return ",".join(str(field) if isinstance(field, str) else _format_float(float(field)) for field in fields)


def _safe_label(case_index: int) -> str:
    return f"LC{case_index:03d}"


def _path_for_include(from_dir: Path, target: Path) -> str:
    return os.path.relpath(target.resolve(), start=from_dir.resolve()).replace(os.sep, "/")


def _build_mapping(
    mapping_rows: list[dict[str, str]], *, case_aware: bool
) -> dict[tuple[int, str] | str, dict[str, str]]:
    mapping: dict[tuple[int, str] | str, dict[str, str]] = {}
    for row_num, row in enumerate(mapping_rows, start=2):
        point_key = text_value(row.get("point_key"))
        if not point_key:
            raise ValidationError(f"[ERROR] load_point_mapping.csv row {row_num}, field 'point_key' is empty.")
        if case_aware:
            case_index = _int_field(row, "case_index", source=f"load_point_mapping.csv row {row_num}")
            key: tuple[int, str] | str = (case_index, point_key)
        else:
            key = point_key
        if key in mapping:
            if case_aware:
                raise ValidationError(
                    f"[ERROR] load_point_mapping.csv row {row_num}, "
                    f"case_index {key[0]} point_key '{key[1]}' is duplicated."
                )
            raise ValidationError(
                f"[ERROR] load_point_mapping.csv row {row_num}, point_key '{point_key}' is duplicated."
            )
        status = text_value(row.get("status")).upper()
        if status not in {"OK", "SKIPPED"}:
            raise ValidationError(
                f"[ERROR] load_point_mapping.csv row {row_num}, point_key '{point_key}' has invalid status '{status}'."
            )
        row["status"] = status
        mapping[key] = row
    return mapping


def generate_solver_deck(
    workdir: str | Path,
    model_path: str | Path,
    out_dir: str | Path,
    config_path: str | Path | Mapping[str, Any] | None = None,
) -> dict[str, Path]:
    """Generate main.fem, subcase.fem, and load.fem from normalized CSV inputs."""
    work = Path(workdir)
    model = Path(model_path)
    if not model.is_absolute():
        model = work / model
    _check_model_is_bulk_include(model)

    config = load_config(config_path)
    load_sid_start = int(config["ids"]["load_sid_start"])
    spc_id = int(config["solver"]["spc_id"])
    cid = int(config["solver"]["cid"])
    displacement_h3d = bool(config["solver"]["output"].get("displacement_h3d", True))
    stress_h3d = bool(config["solver"]["output"].get("stress_h3d", True))

    load_cases_path = work / "load_cases_normalized.csv"
    mapping_path = work / "load_point_mapping.csv"
    load_rows = _read_csv(load_cases_path, NORMALIZED_CASE_COLUMNS)
    mapping_rows, mapping_case_aware = _read_mapping_csv(mapping_path)
    mapping = _build_mapping(mapping_rows, case_aware=mapping_case_aware)

    cases: "OrderedDict[int, dict[str, Any]]" = OrderedDict()
    for row_num, row in enumerate(load_rows, start=2):
        point_key = text_value(row.get("point_key"))
        case_index = _int_field(row, "case_index", source=f"load_cases_normalized.csv row {row_num}")
        map_key: tuple[int, str] | str
        if mapping_case_aware:
            map_key = (case_index, point_key)
        else:
            map_key = point_key
        if map_key not in mapping:
            if mapping_case_aware:
                missing = f"case_index {case_index}, point_key '{point_key}'"
            else:
                missing = f"point_key '{point_key}'"
            raise ValidationError(
                f"[ERROR] load_cases_normalized.csv references {missing}, "
                "but it does not exist in load_point_mapping.csv."
            )
        mapped = mapping[map_key]
        if mapped["status"] != "OK":
            raise ValidationError(
                f"[ERROR] point_key '{point_key}' exists in mapping, but status = {mapped['status']}. "
                "Solver deck generation is stopped."
            )
        load_node_id = _int_field(mapped, "load_node_id", source=f"load_point_mapping.csv point_key '{point_key}'")

        case_name = text_value(row.get("case_name"))
        case = cases.setdefault(
            case_index,
            {
                "case_name": case_name,
                "sid": load_sid_start + len(cases),
                "rows": [],
            },
        )
        if case["case_name"] != case_name:
            raise ValidationError(
                f"[ERROR] case_index {case_index} has inconsistent case_name values: "
                f"{case['case_name']!r} and {case_name!r}."
            )
        case["rows"].append(
            {
                "row_num": row_num,
                "point_key": point_key,
                "load_node_id": load_node_id,
                "force": (
                    _float_field(row, "fx", source=f"load_cases_normalized.csv row {row_num}"),
                    _float_field(row, "fy", source=f"load_cases_normalized.csv row {row_num}"),
                    _float_field(row, "fz", source=f"load_cases_normalized.csv row {row_num}"),
                ),
                "moment": (
                    _float_field(row, "mx", source=f"load_cases_normalized.csv row {row_num}"),
                    _float_field(row, "my", source=f"load_cases_normalized.csv row {row_num}"),
                    _float_field(row, "mz", source=f"load_cases_normalized.csv row {row_num}"),
                ),
            }
        )

    if not cases:
        raise ValidationError("[ERROR] load_cases_normalized.csv contains no load rows.")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    load_path = out / "load.fem"
    subcase_path = out / "subcase.fem"
    main_path = out / "main.fem"

    load_lines: list[str] = ["$ Auto-generated load cards. Do not edit by hand."]
    subcase_lines: list[str] = ["$ Auto-generated subcases. Do not edit by hand."]

    for case_index, case in cases.items():
        sid = case["sid"]
        case_has_load = False
        load_lines.append(f"$ Load case: {case['case_name']}")
        for load_row in case["rows"]:
            if has_nonzero_vector(load_row["force"]):
                load_lines.append(_vector_card("FORCE", sid, load_row["load_node_id"], cid, load_row["force"]))
                case_has_load = True
            if has_nonzero_vector(load_row["moment"]):
                load_lines.append(_vector_card("MOMENT", sid, load_row["load_node_id"], cid, load_row["moment"]))
                case_has_load = True
        if not case_has_load:
            raise ValidationError(
                f"[ERROR] Load case '{case['case_name']}' has no non-zero FORCE or MOMENT values."
            )

        subcase_lines.append(f"$ Original case name: {case['case_name']}")
        subcase_lines.append(f"SUBCASE {case_index}")
        subcase_lines.append(f"    LABEL = {_safe_label(case_index)}")
        subcase_lines.append(f"    LOAD = {sid}")
        subcase_lines.append(f"    SPC = {spc_id}")
        if displacement_h3d:
            subcase_lines.append("    DISPLACEMENT(H3D) = ALL")
        if stress_h3d:
            subcase_lines.append("    STRESS(H3D) = ALL")

    model_include = _path_for_include(out, model)
    main_lines = [
        "$ Auto-generated main deck. Do not edit load/subcase decks by hand.",
        "CEND",
        "INCLUDE 'subcase.fem'",
        "BEGIN BULK",
        f"INCLUDE '{model_include}'",
        "INCLUDE 'load.fem'",
        "ENDDATA",
    ]

    load_path.write_text("\n".join(load_lines) + "\n", encoding="utf-8")
    subcase_path.write_text("\n".join(subcase_lines) + "\n", encoding="utf-8")
    main_path.write_text("\n".join(main_lines) + "\n", encoding="utf-8")

    return {
        "main": main_path,
        "subcase": subcase_path,
        "load": load_path,
    }
