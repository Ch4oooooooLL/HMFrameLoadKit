# HyperMesh 车架强度分析前处理自动化工具 Spec

## 1. 项目定位

本项目用于固化并简化车架强度分析前处理流程，适配环境为：

- HyperMesh 2019
- OptiStruct / Nastran 格式 `.fem`
- Windows 工作环境优先
- Python 3.9+

工具采用：

```text
Python + CSV + HyperMesh Tcl + OptiStruct FEM
```

核心目标：

1. 用标准 Excel 模板统一动力学载荷输入。
2. 用 Python 完成模板生成、数据校验和求解 deck 生成。
3. 用 HyperMesh Tcl 完成载荷节点创建、RBE2 创建和节点映射输出。
4. 将工程判断保留给人工，仅自动化重复性工作。

---

## 2. 非目标

第一版不实现以下功能：

- 自动判断载荷点应该连接哪些车架节点。
- 自动寻找最近节点。
- 自动识别孔边节点。
- 自动创建 RBE3。
- 自动创建 CBUSH。
- 自动导出 `model.fem`。
- 自动提交 OptiStruct 求解。
- 自动后处理云图或报告。

这些功能可以作为后续扩展，但不得影响第一版稳定性。

---

## 3. 总体工作流

```text
1. Python 生成标准载荷模板 LoadTemplate.xlsx

2. 用户或动力学人员填写模板
   - 每个工况一个 sheet
   - 每个 sheet 中包含该工况下所有载荷点的 Fx/Fy/Fz/Mx/My/Mz

3. Python 读取模板并校验

4. Python 输出：
   - load_points_for_hm.csv
   - load_cases_normalized.csv

5. HyperMesh Tcl 读取 load_points_for_hm.csv

6. Tcl 重新编号模型已有节点，从 10000 开始

7. Tcl 逐点创建载荷节点：1001、1002、1003……

8. 用户人工选择每个载荷点对应的车架连接节点

9. Tcl 自动创建 RBE2，并输出：
   - load_point_mapping.csv

10. 用户手动从 HyperMesh 导出：
    - model.fem

11. Python 后处理读取：
    - model.fem
    - load_cases_normalized.csv
    - load_point_mapping.csv

12. Python 生成：
    - main.fem
    - subcase.fem
    - load.fem

13. 用户提交 main.fem 求解
```

---

## 4. 标准载荷模板设计

### 4.1 模板文件

默认名称：

```text
LoadTemplate.xlsx
```

由 Python 自动生成。

### 4.2 保留 Sheet

模板中包含两个保留 sheet：

```text
_README
_CONFIG
```

Python preprocess 时必须忽略这两个 sheet。

其余可见 sheet 全部视为工况 sheet。

### 4.3 工况 Sheet

每个工况独立一个 sheet。

例如：

```text
LC_001_满载制动
LC_002_满载转弯
LC_003_扭转工况
```

每个 sheet 中是一张表，记录该工况分解出的所有载荷点。

### 4.4 工况 Sheet 表头

表头必须固定，顺序必须固定：

| 字段 | 含义 | 是否必填 | 说明 |
|---|---|---|---|
| point_key | 点位编号 | 是 | 例如 P01、P02 |
| name_cn | 中文名称 | 是 | 点位中文描述 |
| name_en | 英文名称 | 否 | 英文描述，可为空，但建议填写 |
| x | X 坐标 | 是 | 默认单位 mm |
| y | Y 坐标 | 是 | 默认单位 mm |
| z | Z 坐标 | 是 | 默认单位 mm |
| fx | X 向力 | 是 | 默认单位 N，允许为 0，不允许空白 |
| fy | Y 向力 | 是 | 默认单位 N，允许为 0，不允许空白 |
| fz | Z 向力 | 是 | 默认单位 N，允许为 0，不允许空白 |
| mx | X 向力矩 | 是 | 默认单位 N·mm，允许为 0，不允许空白 |
| my | Y 向力矩 | 是 | 默认单位 N·mm，允许为 0，不允许空白 |
| mz | Z 向力矩 | 是 | 默认单位 N·mm，允许为 0，不允许空白 |

### 4.5 单位规定

第一版不做单位换算，只做说明和记录。

默认规定：

```text
坐标：mm
力：N
力矩：N·mm
坐标系：有限元模型全局坐标系
```

`_README` 中必须明确写出该单位要求。

如果未来需要支持 N·m、kN、m 等单位，应在后续版本增加单位换算配置。

---

## 5. Python 前处理

### 5.1 命令

```bash
python -m frame_strength_auto.cli template --out LoadTemplate.xlsx
python -m frame_strength_auto.cli preprocess --xlsx LoadTemplate.xlsx --out intermediate
```

### 5.2 template 命令

生成模板时要求：

- 自动创建 `_README` sheet。
- 自动创建 `_CONFIG` sheet。
- 自动创建一个示例工况 sheet。
- 表头加粗。
- 冻结首行。
- 设置合理列宽。
- 数值列设置为数值格式。
- 可包含 1 至 2 行示例数据，但应明确标注为示例。

### 5.3 preprocess 输入

输入为填写后的 `LoadTemplate.xlsx`。

### 5.4 preprocess 校验规则

#### 5.4.1 Sheet 检查

必须检查：

- 是否至少存在一个工况 sheet。
- 是否存在空工况 sheet。
- 工况 sheet 是否可见。
- 工况 sheet 表头是否完全等于标准表头。

#### 5.4.2 行检查

对每个工况 sheet 的每一行，检查：

- `point_key` 不为空。
- `name_cn` 不为空。
- `x/y/z` 不为空且可转为数字。
- `fx/fy/fz/mx/my/mz` 不为空且可转为数字。
- 同一 sheet 内 `point_key` 不重复。

允许：

```text
fx = 0
fy = 0
fz = 0
mx = 0
my = 0
mz = 0
```

不允许空白。

#### 5.4.3 跨工况一致性检查

同一个 `point_key` 出现在多个工况 sheet 中时，必须满足：

- `name_cn` 一致。
- `name_en` 一致，允许都为空。
- `x/y/z` 一致。

坐标比较允许一个很小的容差，默认：

```text
1e-6
```

如果不一致，必须报错并指出：

- point_key
- 工况 sheet 名称
- 行号
- 冲突字段
- 两个冲突值

### 5.5 preprocess 输出 1：load_points_for_hm.csv

用途：供 HyperMesh Tcl 读取。

编码：

```text
UTF-8 with BOM
```

字段顺序：

```text
point_index,point_key,name_cn,name_en,x,y,z,target_node_id
```

说明：

- `point_index` 从 1 开始。
- `point_key` 来自模板。
- `target_node_id` 从配置中的 `load_node_start_id` 开始，默认 1001。
- 点位顺序按第一次出现的工况 sheet 顺序和行顺序确定。

示例：

```csv
point_index,point_key,name_cn,name_en,x,y,z,target_node_id
1,P01,前悬左支点,Front_L,1234.5,567.8,901.2,1001
2,P02,前悬右支点,Front_R,1234.5,-567.8,901.2,1002
```

### 5.6 preprocess 输出 2：load_cases_normalized.csv

用途：供 Python 后处理生成载荷 deck。

编码：

```text
UTF-8 with BOM
```

字段顺序：

```text
case_index,case_name,point_key,fx,fy,fz,mx,my,mz
```

说明：

- `case_index` 从 1 开始，按 sheet 顺序生成。
- `case_name` 使用 sheet 名称。
- 一行表示某一工况下某一载荷点的载荷。

示例：

```csv
case_index,case_name,point_key,fx,fy,fz,mx,my,mz
1,LC_001_满载制动,P01,1000,0,-5000,0,20000,0
1,LC_001_满载制动,P02,1000,0,-5000,0,20000,0
2,LC_002_扭转工况,P01,0,0,-8000,10000,0,0
```

---

## 6. HyperMesh Tcl 交互流程

### 6.1 脚本文件

```text
hm_tcl/load_point_builder.tcl
```

### 6.2 输入文件

```text
load_points_for_hm.csv
```

### 6.3 编码要求

Tcl 读取 CSV 时应显式设置编码：

```tcl
fconfigure $fp -encoding utf-8
```

如果 HyperMesh 2019 环境中中文显示异常，UI 可以优先显示 `name_en` 或 `point_key`，但 mapping 文件必须保留中文字段。

### 6.4 初始化节点编号

脚本开始时，应提供“初始化模型节点编号”步骤。

规则：

```text
将模型已有所有节点重新编号，从 10000 开始。
```

要求：

- 确认 1001、1002、1003……目标载荷节点 ID 未被占用。
- 如果存在冲突，先提示用户执行整体节点重编号。
- 如果脚本自动执行重编号，必须在 UI 或日志中提示。

默认配置：

```text
load_node_start_id = 1001
model_node_renumber_start_id = 10000
rbe2_start_id = 9001001
```

### 6.5 创建载荷节点

对每一个点位：

- 使用 CSV 中的 `x/y/z` 创建节点。
- 节点 ID 使用 `target_node_id`。
- 节点应放入专用 component，例如：

```text
AUTO_LOAD_NODES
```

### 6.6 视角定位

每创建一个载荷节点后，脚本应尝试：

- 显示当前载荷节点。
- 将视角定位或缩放到当前点附近。

如果具体 HyperMesh Tcl 命令不稳定，该功能允许降级为：

- 高亮当前节点。
- 在 UI 中显示当前节点 ID 和坐标。

### 6.7 人工选点

当前载荷节点创建后，脚本暂停。

用户需要在 HyperMesh 中手动选择车架连接节点。

脚本不得自动选择连接节点。

禁止：

- 自动最近节点。
- 自动半径搜索。
- 自动孔边识别。
- 自动推荐连接 component。

### 6.8 创建 RBE2

用户点击“创建 RBE2”后：

- 当前载荷节点作为 RBE2 独立节点。
- 用户当前选择的节点作为 RBE2 从属节点。
- 自由度使用 `123456`。
- RBE2 ID 从 `rbe2_start_id` 开始递增。
- RBE2 放入专用 component，例如：

```text
AUTO_LOAD_RBE2
```

如果用户未选择任何连接节点，脚本必须提示错误，不得创建 RBE2。

### 6.9 UI 要求

Tcl UI 使用简单 Tk 界面即可。

至少包含：

```text
当前进度：i / total
point_key
name_cn
name_en
load_node_id
x / y / z

按钮：
- 创建 RBE2
- 跳过当前点
- 保存 mapping
- 退出
```

### 6.10 输出 mapping

Tcl 输出：

```text
load_point_mapping.csv
```

编码：

```text
UTF-8 with BOM
```

字段顺序：

```text
point_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status
```

示例：

```csv
point_key,name_cn,name_en,load_node_id,rbe2_id,connected_node_ids,status
P01,前悬左支点,Front_L,1001,9001001,"12031 12032 12033 12034",OK
P02,前悬右支点,Front_R,1002,9001002,"12111 12112 12113 12114",OK
P03,后悬左支点,Rear_L,1003,,,SKIPPED
```

`status` 取值：

```text
OK
SKIPPED
```

---

## 7. 用户手动导出 model.fem

Tcl 完成后，用户手动从 HyperMesh 导出模型。

导出文件命名为：

```text
model.fem
```

该模型应包含：

- 原车架模型。
- 重新编号后的节点。
- 自动创建的载荷节点。
- 自动创建的 RBE2。

### 7.1 推荐导出形式

推荐导出为 **bulk-data include 文件**，即不包含：

```text
CEND
BEGIN BULK
ENDDATA
```

这样最终 `main.fem` 可以安全 INCLUDE：

```text
model.fem
```

### 7.2 完整 deck 风险

如果 `model.fem` 是 HyperMesh 导出的完整 deck，可能包含：

```text
CEND
BEGIN BULK
ENDDATA
```

此时如果在 `main.fem` 中再次 INCLUDE，会出现 deck 嵌套风险。

因此 Python 后处理必须检查 `model.fem` 内容：

- 如果未发现 `CEND`、`BEGIN BULK`、`ENDDATA`，按 bulk include 处理。
- 如果发现完整 deck 标记，第一版允许直接终止并提示用户重新导出 bulk-data include。
- 后续版本可以增加自动提取 bulk 数据的功能，但第一版不强制实现。

---

## 8. Python 后处理

### 8.1 命令

```bash
python -m frame_strength_auto.cli generate --workdir . --model model.fem --out generated
```

### 8.2 输入文件

默认从工作目录读取：

```text
model.fem
load_cases_normalized.csv
load_point_mapping.csv
```

### 8.3 输入校验

必须检查：

1. 三个输入文件是否存在。
2. `model.fem` 是否为 bulk-data include 形式。
3. `load_cases_normalized.csv` 中所有 `point_key` 是否都存在于 mapping。
4. mapping 中对应点位 `status` 是否为 `OK`。
5. `load_node_id` 是否为有效整数。
6. 同一个工况是否至少有一个非零载荷。

如果不满足，必须终止并输出明确错误。

### 8.4 FORCE / MOMENT 生成规则

对于某一行载荷：

```text
fx, fy, fz
```

如果三者不全为 0，则生成 FORCE。

推荐生成方式：

```text
FORCE, SID, GID, CID, F, N1, N2, N3
```

其中：

```text
F = sqrt(fx^2 + fy^2 + fz^2)
N1 = fx / F
N2 = fy / F
N3 = fz / F
```

`CID = 0`，表示全局坐标系。

力矩同理：

```text
MOMENT, SID, GID, CID, M, N1, N2, N3
```

其中：

```text
M = sqrt(mx^2 + my^2 + mz^2)
N1 = mx / M
N2 = my / M
N3 = mz / M
```

### 8.5 load.fem

每个工况使用唯一 SID。

默认：

```text
load_sid_start = 10001
```

示例：

```text
$ Load case: LC_001_满载制动
FORCE,10001,1001,0,5099.0195,0.196116,0.0,-0.980581
MOMENT,10001,1001,0,20000.0,0.0,1.0,0.0
```

多个 FORCE / MOMENT 使用同一个 SID，SUBCASE 直接引用该 SID。

### 8.6 subcase.fem

每个工况生成一个 SUBCASE。

示例：

```text
SUBCASE 1
    LABEL = LC001
    LOAD = 10001
    SPC = 1
    DISPLACEMENT(H3D) = ALL
    STRESS(H3D) = ALL
```

说明：

- `LABEL` 使用 ASCII 安全字符串，例如 LC001、LC002。
- 原始中文工况名称以注释形式保留。
- `SPC` 默认从配置读取，默认 1。

### 8.7 main.fem

推荐生成：

```text
CEND
INCLUDE 'subcase.fem'
BEGIN BULK
INCLUDE 'model.fem'
INCLUDE 'load.fem'
ENDDATA
```

注意：

这要求 `model.fem` 必须是 bulk-data include。

---

## 9. 配置文件

默认配置：

```yaml
ids:
  load_node_start_id: 1001
  model_node_renumber_start_id: 10000
  rbe2_start_id: 9001001
  load_sid_start: 10001

solver:
  spc_id: 1
  cid: 0
  output:
    displacement_h3d: true
    stress_h3d: true

units:
  coordinate: mm
  force: N
  moment: Nmm
  coordinate_system: global

validation:
  coordinate_tolerance: 1.0e-6
```

---

## 10. 错误信息要求

所有错误信息必须可定位。

示例：

```text
[ERROR] Sheet 'LC_002_满载转弯', row 8, field 'fx' is empty. Use 0 if no force exists.
```

```text
[ERROR] point_key 'P03' has inconsistent coordinates:
- LC_001_满载制动 row 5: x = 1200.0
- LC_002_满载转弯 row 7: x = 1201.5
```

```text
[ERROR] load_cases_normalized.csv references point_key 'P08', but it does not exist in load_point_mapping.csv.
```

```text
[ERROR] point_key 'P05' exists in mapping, but status = SKIPPED. Solver deck generation is stopped.
```

---

## 11. 测试要求

至少提供以下测试：

1. 模板生成是否成功。
2. 正常模板能否生成两个 CSV。
3. 空 fx/fy/fz/mx/my/mz 是否报错。
4. 同一 point_key 跨工况坐标不一致是否报错。
5. 缺失 mapping 是否报错。
6. mapping 中存在 SKIPPED 是否报错。
7. FORCE / MOMENT 方向向量和幅值是否正确。
8. `model.fem` 含 `BEGIN BULK` 时是否给出 deck 嵌套风险提示。

---

## 12. 第一版验收流程

最小闭环验收：

```bash
# 1. 生成模板
python -m frame_strength_auto.cli template --out examples/LoadTemplate.xlsx

# 2. 使用示例数据前处理
python -m frame_strength_auto.cli preprocess --xlsx examples/LoadTemplate.xlsx --out intermediate

# 3. 在 HyperMesh 2019 中运行
# hm_tcl/load_point_builder.tcl
# 人工选择节点并生成 load_point_mapping.csv

# 4. 手动导出 model.fem，并放到同一工作目录

# 5. 生成求解文件
python -m frame_strength_auto.cli generate --workdir . --model model.fem --out generated
```

最终生成：

```text
generated/main.fem
generated/subcase.fem
generated/load.fem
```

用户提交：

```text
main.fem
```

进行 OptiStruct 求解。

---

## 13. 后续扩展方向

第一版完成后，可以考虑：

1. 自动识别孔边节点，但必须保留人工确认。
2. 增加 RBE3 连接方式。
3. 增加 CBUSH 连接方式。
4. 增加求解提交按钮。
5. 增加 HyperView 后处理脚本。
6. 增加 Excel 汇总报告。
7. 增加点位可视化检查报告。

这些功能不得影响第一版的基础流程。
