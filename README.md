# HMFrameLoadKit

HyperMesh 2019 + OptiStruct 车架强度分析前处理半自动化工具。

本项目把重复、容易出错的载荷点编号、CSV 交换、载荷 deck、工况 deck 和主控 deck 生成自动化；车架连接节点的工程判断仍保留给用户在 HyperMesh 中手动选择。

## 目录

```text
config/default_config.yaml          默认 ID 和求解配置
frame_strength_auto/                Python 模块
hm_tcl/load_point_builder.tcl       HyperMesh Tcl 人工建 RBE2 脚本
examples/example_load_template.xlsx 示例模板
tests/                              单元测试
```

## 安装

```bash
python -m pip install -r requirements.txt
```

也可以直接启动 GUI。GUI 会使用当前 Python 自动检查并安装运行依赖：

```bash
python -m frame_strength_auto.gui
```

Windows 下也可以双击：

```text
run_gui.bat
```

GUI 提供三个入口：

- 创建标准载荷模板。
- 读取填写后的模板并生成 `load_points_for_hm.csv`、`load_cases_normalized.csv`。
- 读取 `model.fem`、`load_cases_normalized.csv`、`load_point_mapping.csv` 并生成 `main.fem`、`subcase.fem`、`load.fem`。

## 制作离线安装器 exe

构建安装器：

```bash
python -m pip install -r requirements.txt
python scripts/build_installer.py
```

或双击：

```text
scripts/build_installer.bat
```

生成文件：

```text
release/HMFrameLoadKit_Setup.exe
```

这个安装器是单个 exe。它内部包含：

- GUI 程序本体。
- PyInstaller 打包出的 Python 运行时。
- Tk/Tcl GUI 运行文件。
- `openpyxl`、`PyYAML` 等 Python 依赖。
- `config/`、`hm_tcl/`、`examples/`、README 和 spec。

用户运行 `HMFrameLoadKit_Setup.exe` 后，会默认安装到：

```text
%LOCALAPPDATA%\HMFrameLoadKit
```

安装界面也可以点击 `Browse...` 选择用户自定义目录。

并在当前用户桌面创建：

```text
HM Frame Load Kit.lnk
```

安装过程不需要管理员权限。

程序主界面的 `HyperMesh Tcl` 区块提供 `Copy Path` 按钮，可以自动复制：

```text
hm_tcl/load_point_builder.tcl
```

的绝对路径，便于在 HyperMesh 2019 中执行 `source`。

## 最小闭环

1. 生成标准载荷模板：

```bash
python -m frame_strength_auto.cli template --out examples/LoadTemplate.xlsx
```

2. 填写模板后生成中间 CSV：

```bash
python -m frame_strength_auto.cli preprocess --xlsx examples/LoadTemplate.xlsx --out intermediate
```

输出：

```text
intermediate/load_points_for_hm.csv
intermediate/load_cases_normalized.csv
```

3. 在 HyperMesh 2019 中运行 Tcl：

```tcl
cd path/to/intermediate
source path/to/hm_tcl/load_point_builder.tcl
```

Tcl 会读取 `load_points_for_hm.csv`，创建载荷节点，并在每个点等待用户手动选择车架连接节点后创建 RBE2。最终保存：

```text
load_point_mapping.csv
```

4. 用户从 HyperMesh 手动导出 bulk-data include 形式的 `model.fem`。

`model.fem` 不应包含：

```text
CEND
BEGIN BULK
ENDDATA
```

5. 生成求解文件：

```bash
python -m frame_strength_auto.cli generate --workdir intermediate --model model.fem --out generated
```

输出：

```text
generated/main.fem
generated/subcase.fem
generated/load.fem
```

提交 OptiStruct 时使用 `generated/main.fem`。

## 输入模板格式

每个可见、非保留 sheet 是一个工况。保留 sheet：

```text
_README
_CONFIG
```

工况 sheet 表头必须完全等于：

```text
point_key, name_cn, name_en, x, y, z, fx, fy, fz, mx, my, mz
```

`name_en` 可为空。`point_key`、`name_cn`、坐标和 6 个载荷分量不能为空；如果某个方向没有载荷，请填 `0`。

## 输出说明

`preprocess` 输出：

```text
load_points_for_hm.csv       给 HyperMesh Tcl 使用
load_cases_normalized.csv    给 Python generate 使用
```

`load_point_mapping.csv` 由 Tcl 输出，格式：

```text
point_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status
```

`generate` 会验证：

- `load_cases_normalized.csv` 中所有 `point_key` 必须存在于 mapping。
- mapping 中对应点的 `status` 必须为 `OK`。
- `load_node_id` 必须为整数。
- 每个工况至少有一条非零 FORCE 或 MOMENT。
- `model.fem` 必须是 bulk-data include，不能是完整 deck。

## 测试

```bash
python -m pytest
```
