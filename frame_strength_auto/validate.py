from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

from .constants import LOAD_COLUMNS, RESERVED_SHEETS


class ValidationError(RuntimeError):
    """Raised for user-fixable input validation failures."""


@dataclass(frozen=True)
class PointDefinition:
    point_key: str
    name_cn: str
    name_en: str
    x: float
    y: float
    z: float
    first_sheet: str
    first_row: int


def is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def text_value(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def number_value(value: Any, *, sheet: str, row: int, field: str) -> float:
    if is_blank(value):
        raise ValidationError(
            f"[ERROR] Sheet '{sheet}', row {row}, field '{field}' is empty. Use 0 if no load exists."
        )
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(
            f"[ERROR] Sheet '{sheet}', row {row}, field '{field}' must be numeric, got {value!r}."
        ) from exc
    if not math.isfinite(number):
        raise ValidationError(
            f"[ERROR] Sheet '{sheet}', row {row}, field '{field}' must be a finite number, got {value!r}."
        )
    return number


def validate_case_sheet_name(name: str) -> None:
    if name in RESERVED_SHEETS:
        return
    if name.startswith("_"):
        raise ValidationError(
            f"[ERROR] Sheet '{name}' uses a reserved prefix. Rename load case sheets without leading '_'."
        )
    if len(name) > 31:
        raise ValidationError(f"[ERROR] Sheet '{name}' is longer than Excel's 31-character limit.")
    if re.search(r"[\[\]\:\*\?\/\\]", name):
        raise ValidationError(f"[ERROR] Sheet '{name}' contains invalid Excel sheet-name characters.")


def validate_header(actual: list[Any], *, sheet: str) -> None:
    normalized = [text_value(value) for value in actual[: len(LOAD_COLUMNS)]]
    if normalized != LOAD_COLUMNS:
        raise ValidationError(
            f"[ERROR] Sheet '{sheet}' header must exactly be: {', '.join(LOAD_COLUMNS)}. "
            f"Got: {', '.join(normalized)}."
        )


def assert_point_consistency(
    points: dict[str, PointDefinition],
    point_key: str,
    name_cn: str,
    name_en: str,
    x: float,
    y: float,
    z: float,
    *,
    sheet: str,
    row: int,
    tolerance: float,
) -> None:
    previous = points.get(point_key)
    if previous is None:
        return

    checks = [
        ("name_cn", previous.name_cn, name_cn),
        ("name_en", previous.name_en, name_en),
        ("x", previous.x, x),
        ("y", previous.y, y),
        ("z", previous.z, z),
    ]
    for field, old_value, new_value in checks:
        if field in {"x", "y", "z"}:
            same = abs(float(old_value) - float(new_value)) <= tolerance
        else:
            same = old_value == new_value
        if not same:
            raise ValidationError(
                f"[ERROR] point_key '{point_key}' has inconsistent field '{field}': "
                f"{previous.first_sheet} row {previous.first_row} = {old_value!r}; "
                f"{sheet} row {row} = {new_value!r}."
            )


def has_nonzero_vector(values: tuple[float, float, float], tolerance: float = 1.0e-12) -> bool:
    return any(abs(value) > tolerance for value in values)
