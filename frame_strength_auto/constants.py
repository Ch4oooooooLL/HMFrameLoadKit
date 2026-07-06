RESERVED_SHEETS = {"_README", "_CONFIG"}

LOAD_COLUMNS = [
    "point_key",
    "name_cn",
    "name_en",
    "x",
    "y",
    "z",
    "fx",
    "fy",
    "fz",
    "mx",
    "my",
    "mz",
]

LOAD_POINT_COLUMNS = [
    "case_index",
    "case_name",
    "point_index",
    "point_key",
    "name_cn",
    "name_en",
    "x",
    "y",
    "z",
    "target_node_id",
]

LEGACY_LOAD_POINT_COLUMNS = [
    "point_index",
    "point_key",
    "name_cn",
    "name_en",
    "x",
    "y",
    "z",
    "target_node_id",
]

NORMALIZED_CASE_COLUMNS = [
    "case_index",
    "case_name",
    "point_key",
    "fx",
    "fy",
    "fz",
    "mx",
    "my",
    "mz",
]

MAPPING_COLUMNS = [
    "case_index",
    "case_name",
    "point_key",
    "name_cn",
    "name_en",
    "load_node_id",
    "rbe2_id",
    "connected_node_ids",
    "status",
]

LEGACY_MAPPING_COLUMNS = [
    "point_key",
    "name_cn",
    "name_en",
    "load_node_id",
    "rbe2_id",
    "connected_node_ids",
    "status",
]

DEFAULT_CONFIG = {
    "ids": {
        "load_node_start_id": 1001,
        "model_node_renumber_start_id": 10000,
        "rbe2_start_id": 9001001,
        "load_sid_start": 10001,
    },
    "solver": {
        "spc_id": 1,
        "cid": 0,
        "output": {
            "displacement_h3d": True,
            "stress_h3d": True,
        },
    },
    "units": {
        "coordinate": "mm",
        "force": "N",
        "moment": "Nmm",
        "coordinate_system": "global",
    },
    "validation": {
        "coordinate_tolerance": 1.0e-6,
    },
}
