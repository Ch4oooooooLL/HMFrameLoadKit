# 给 Agent 的任务 Prompt

你需要开发一套适用于 **HyperMesh 2019 + OptiStruct** 的车架强度分析前处理半自动化工具。项目采用 **Python + HyperMesh Tcl** 架构。

请严格阅读并遵守同目录下的 `spec.md`。如果实现细节与本 Prompt 存在冲突，以 `spec.md` 为准。

## 一、项目背景

当前车架强度分析流程如下：动力学部门根据真实工况完成载荷分解，并给出多个工况下、多个载荷点上的力和力矩。强度分析人员需要在 HyperMesh 中根据这些载荷点坐标创建加载节点，通过人工判断选择车架上实际需要连接的节点，然后创建 RBE2，将载荷点与车架连接。随后需要根据载荷点 ID 和工况载荷手动编辑 `.fem` 文件，组织模型文件、载荷文件、工况文件和主控文件。

该流程中有大量重复劳动，尤其是：点位编号、节点 ID 记录、载荷文件生成、工况文件生成、主控文件组织。这些部分应自动化。载荷点如何连接车架属于工程判断，必须保留人工选择，不允许脚本自动替代判断。

## 二、开发目标

开发一套工具，实现以下目标：

1. Python 自动生成标准载荷输入模板 `.xlsx`。
2. 模板中每个工况独立放在一个 sheet 中，每个 sheet 记录该工况分解出来的所有载荷点和对应 Fx/Fy/Fz/Mx/My/Mz。
3. Python 读取填写后的模板，进行严格数据检查。
4. Python 输出 HyperMesh Tcl 可读取的中间文件。
5. HyperMesh Tcl 读取中间文件，自动创建载荷节点，并在每个载荷点暂停，等待用户人工选择车架连接节点。
6. 用户点击确认后，Tcl 自动创建 RBE2，并输出点位与节点 ID 的映射文件。
7. 用户手动从 HyperMesh 导出包含载荷节点和 RBE2 的 `model.fem`。
8. Python 后处理读取 `model.fem`、载荷数据、mapping 文件，自动生成最终求解所需文件。

## 三、必须遵守的核心原则

1. **工程判断保留人工**：Tcl 不得自动寻找最近节点、不得自动推荐孔边节点、不得自动选择连接节点。
2. **Python 与 Tcl 解耦**：二者只通过 CSV 文件交互。
3. **模板格式固定**：工具不需要兼容任意格式的动力学 Excel，只支持本工具生成的标准模板。
4. **用户手动导出模型**：本工具不负责自动导出 `model.fem`。
5. **禁止手动改载荷 deck**：最终 `load.fem`、`subcase.fem`、`main.fem` 必须由 Python 自动生成。
6. **优先保证稳定性**：第一版不要加入自动选点、自动识别孔、自动后处理报告、自动提交求解等高级功能。

## 四、你需要交付的内容

请实现一个完整项目，至少包含：

```text
FrameStrengthAuto/
├── README.md
├── spec.md
├── requirements.txt
├── config/
│   └── default_config.yaml
├── frame_strength_auto/
│   ├── __init__.py
│   ├── template.py
│   ├── preprocess.py
│   ├── validate.py
│   ├── fem_writer.py
│   └── cli.py
├── hm_tcl/
│   └── load_point_builder.tcl
├── examples/
│   └── example_load_template.xlsx
└── tests/
    └── test_preprocess.py
```

可以根据实际情况调整目录，但必须保持模块化。

## 五、Python 功能要求

Python 至少提供三个命令：

```bash
python -m frame_strength_auto.cli template --out LoadTemplate.xlsx
python -m frame_strength_auto.cli preprocess --xlsx LoadTemplate.xlsx --out intermediate
python -m frame_strength_auto.cli generate --workdir . --model model.fem --out generated
```

### 1. template

生成标准 xlsx 模板。

模板要求：

- 包含 `_README` sheet。
- 包含 `_CONFIG` sheet。
- 包含至少一个示例工况 sheet，例如 `LC_001_示例工况`。
- 每个工况 sheet 的列固定为：

```text
point_key, name_cn, name_en, x, y, z, fx, fy, fz, mx, my, mz
```

每个工况对应一个独立 sheet；一个 sheet 中包含该工况分解出来的所有载荷情况。

### 2. preprocess

读取填写后的模板。

忽略保留 sheet：

```text
_README
_CONFIG
```

其余可见 sheet 均视为工况 sheet。

需要检查：

- 是否存在至少一个工况 sheet。
- 每个工况 sheet 表头是否完全正确。
- point_key 是否为空。
- 坐标 x/y/z 是否为空。
- fx/fy/fz/mx/my/mz 是否为空。允许为 0，但不允许空白。
- 同一工况内 point_key 是否重复。
- 同一 point_key 在不同工况中的坐标、中文名、英文名是否一致。
- sheet 名称是否合法。

preprocess 输出两个文件：

```text
load_points_for_hm.csv
load_cases_normalized.csv
```

### 3. generate

读取：

```text
model.fem
load_cases_normalized.csv
load_point_mapping.csv
```

自动生成：

```text
main.fem
subcase.fem
load.fem
```

要求：

- 如果 `load_cases_normalized.csv` 中的 point_key 在 `load_point_mapping.csv` 中找不到，必须报错并终止。
- 如果 mapping 中该点状态不是 `OK`，必须报错并终止。
- 每个工况生成一个 SUBCASE。
- 每个工况使用唯一 load SID。
- 每个非零力向量生成 FORCE。
- 每个非零力矩向量生成 MOMENT。
- 全零载荷不生成对应卡片。
- 输出文件使用 OptiStruct / Nastran 可读的 free-field 格式。

关于 `model.fem`：

- 推荐用户导出为 bulk-data include 形式，即不包含 `CEND`、`BEGIN BULK`、`ENDDATA`。
- 如果检测到 `model.fem` 是完整 deck，必须给出明确提示，说明可能存在嵌套 deck 风险。第一版可以直接终止，也可以实现自动提取 bulk 数据；具体按 `spec.md` 的要求执行。

## 六、HyperMesh Tcl 功能要求

Tcl 脚本名称：

```text
hm_tcl/load_point_builder.tcl
```

功能：

1. 读取 `load_points_for_hm.csv`。
2. 将现有模型节点整体重新编号，从 10000 开始，确保 1001、1002、1003……这些载荷节点 ID 空出来。
3. 按 CSV 中的坐标逐个创建载荷节点，节点 ID 采用 `target_node_id`。
4. 自动定位视角到当前载荷节点附近。
5. 暂停，等待用户在 HyperMesh 中人工选择车架连接节点。
6. 用户点击“创建 RBE2”后：
   - 当前载荷节点作为 RBE2 独立节点；
   - 用户选择的节点作为 RBE2 从属节点；
   - 创建 RBE2；
   - 记录映射信息；
   - 自动进入下一个点。
7. 支持“跳过”当前点。
8. 支持“保存并退出”。
9. 最终输出 `load_point_mapping.csv`。

Tcl 输出格式：

```text
point_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status
```

其中 `connected_node_ids` 可以使用空格分隔。

status 至少支持：

```text
OK
SKIPPED
```

## 七、验收标准

请至少提供一个可运行的最小闭环示例：

1. 生成模板。
2. 使用示例模板运行 preprocess，生成两个 CSV。
3. 给出 Tcl 如何在 HyperMesh 2019 中加载和运行的说明。
4. 使用模拟的 `load_point_mapping.csv` 和 `model.fem` 运行 generate，生成 `main.fem`、`subcase.fem`、`load.fem`。
5. Python 单元测试覆盖基础数据校验和 FEM 生成逻辑。

## 八、实现风格要求

- 代码必须有清晰注释。
- 错误信息必须明确告诉用户具体哪个 sheet、哪一行、哪个字段有问题。
- 文件路径不要写死。
- 所有 ID 起始值要放到配置中，默认值为：
  - load_node_start_id = 1001
  - model_node_renumber_start_id = 10000
  - rbe2_start_id = 9001001
  - load_sid_start = 10001
  - spc_id = 1
- 不要使用复杂 GUI；Tcl 只需要简单 Tk 面板即可。
- 第一版只实现 RBE2，不实现 RBE3/CBUSH，但代码结构应允许后续扩展。
