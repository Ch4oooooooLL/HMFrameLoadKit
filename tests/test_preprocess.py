from __future__ import annotations

import csv
from pathlib import Path

import pytest
from openpyxl import load_workbook

from frame_strength_auto.dependencies import RUNTIME_DEPENDENCIES, missing_runtime_dependencies
from frame_strength_auto.fem_writer import generate_solver_deck
from frame_strength_auto.preprocess import preprocess_workbook
from frame_strength_auto.template import create_template
from frame_strength_auto.validate import ValidationError


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def test_template_and_preprocess_outputs_csv(tmp_path: Path) -> None:
    xlsx = tmp_path / "LoadTemplate.xlsx"
    out = tmp_path / "intermediate"

    create_template(xlsx)
    outputs = preprocess_workbook(xlsx, out)

    points = _read_csv(outputs["load_points_for_hm"])
    cases = _read_csv(outputs["load_cases_normalized"])
    assert [row["point_key"] for row in points] == ["P01", "P02"]
    assert points[0]["target_node_id"] == "1001"
    assert len(cases) == 2
    assert cases[0]["case_name"] == "LC_001_示例工况"


def test_runtime_dependencies_are_available() -> None:
    assert {item.import_name for item in RUNTIME_DEPENDENCIES} == {"openpyxl", "yaml"}
    assert missing_runtime_dependencies() == []


def test_preprocess_rejects_empty_load_component(tmp_path: Path) -> None:
    xlsx = tmp_path / "LoadTemplate.xlsx"
    create_template(xlsx)
    wb = load_workbook(xlsx)
    ws = wb["LC_001_示例工况"]
    ws["G2"] = None
    wb.save(xlsx)

    with pytest.raises(ValidationError, match="field 'fx' is empty"):
        preprocess_workbook(xlsx, tmp_path / "intermediate")


def test_preprocess_rejects_cross_case_coordinate_conflict(tmp_path: Path) -> None:
    xlsx = tmp_path / "LoadTemplate.xlsx"
    create_template(xlsx)
    wb = load_workbook(xlsx)
    source = wb["LC_001_示例工况"]
    target = wb.copy_worksheet(source)
    target.title = "LC_002_冲突工况"
    target["D2"] = 9999
    wb.save(xlsx)

    with pytest.raises(ValidationError, match="inconsistent field 'x'"):
        preprocess_workbook(xlsx, tmp_path / "intermediate")


def test_generate_solver_deck_success(tmp_path: Path) -> None:
    xlsx = tmp_path / "LoadTemplate.xlsx"
    workdir = tmp_path / "work"
    out = tmp_path / "generated"
    create_template(xlsx)
    preprocess_workbook(xlsx, workdir)

    mapping = workdir / "load_point_mapping.csv"
    mapping.write_text(
        "point_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status\n"
        "P01,前悬左支点,Front_L,1001,9001001,\"12031 12032\",OK\n"
        "P02,前悬右支点,Front_R,1002,9001002,\"12111 12112\",OK\n",
        encoding="utf-8-sig",
    )
    model = workdir / "model.fem"
    model.write_text("$ bulk include only\nGRID,10000,,0.,0.,0.\n", encoding="utf-8")

    outputs = generate_solver_deck(workdir, "model.fem", out)

    load_text = outputs["load"].read_text(encoding="utf-8")
    subcase_text = outputs["subcase"].read_text(encoding="utf-8")
    main_text = outputs["main"].read_text(encoding="utf-8")
    assert "FORCE,10001,1001,0,5099.019514" in load_text
    assert "MOMENT,10001,1001,0,20000" in load_text
    assert "SUBCASE 1" in subcase_text
    assert "INCLUDE '../work/model.fem'" in main_text


def test_generate_rejects_missing_mapping(tmp_path: Path) -> None:
    xlsx = tmp_path / "LoadTemplate.xlsx"
    workdir = tmp_path / "work"
    create_template(xlsx)
    preprocess_workbook(xlsx, workdir)
    (workdir / "load_point_mapping.csv").write_text(
        "point_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status\n"
        "P01,前悬左支点,Front_L,1001,9001001,\"12031 12032\",OK\n",
        encoding="utf-8-sig",
    )
    (workdir / "model.fem").write_text("$ bulk include only\n", encoding="utf-8")

    with pytest.raises(ValidationError, match="P02"):
        generate_solver_deck(workdir, "model.fem", tmp_path / "generated")


def test_generate_rejects_skipped_mapping(tmp_path: Path) -> None:
    xlsx = tmp_path / "LoadTemplate.xlsx"
    workdir = tmp_path / "work"
    create_template(xlsx)
    preprocess_workbook(xlsx, workdir)
    (workdir / "load_point_mapping.csv").write_text(
        "point_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status\n"
        "P01,前悬左支点,Front_L,1001,9001001,\"12031 12032\",OK\n"
        "P02,前悬右支点,Front_R,1002,,,SKIPPED\n",
        encoding="utf-8-sig",
    )
    (workdir / "model.fem").write_text("$ bulk include only\n", encoding="utf-8")

    with pytest.raises(ValidationError, match="status = SKIPPED"):
        generate_solver_deck(workdir, "model.fem", tmp_path / "generated")


def test_generate_rejects_complete_deck_model(tmp_path: Path) -> None:
    workdir = tmp_path / "work"
    workdir.mkdir()
    (workdir / "load_cases_normalized.csv").write_text(
        "case_index,case_name,point_key,fx,fy,fz,mx,my,mz\n",
        encoding="utf-8-sig",
    )
    (workdir / "load_point_mapping.csv").write_text(
        "point_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status\n",
        encoding="utf-8-sig",
    )
    (workdir / "model.fem").write_text("CEND\nBEGIN BULK\nENDDATA\n", encoding="utf-8")

    with pytest.raises(ValidationError, match="complete deck"):
        generate_solver_deck(workdir, "model.fem", tmp_path / "generated")
