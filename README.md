# HMFrameLoadKit Installer Package

本项目用于打包 **HyperMesh 2019 + OptiStruct** 车架强度分析前处理自动化工具的 Windows 离线安装器 exe。

## 目录结构

* `config/` - 默认配置模板文件
* `frame_strength_auto/` - 工具的 Python GUI 与核心处理逻辑
* `hm_tcl/` - HyperMesh 2019 中运行的 Tcl 交互脚本
* `scripts/` - 打包可执行程序的编译与安装器脚本
* `examples/` - 供打包和分发的标准模板与工作流示例文件

## 制作安装器 exe

### 1. 安装打包环境与依赖
请在 Python 3.9+ 独立环境下，安装打包所需的依赖项：
```bash
python -m pip install -r requirements.txt
```

### 2. 构建离线安装包
运行打包脚本：
```bash
python scripts/build_installer.py
```
或者在 Windows 环境下直接双击运行：
```cmd
scripts\build_installer.bat
```

### 3. 生成产物
构建成功后，会在以下位置生成单文件离线安装包：
```text
release/HMFrameLoadKit_Setup.exe
```

## 安装与分发

生成的 `HMFrameLoadKit_Setup.exe` 安装器集成了 Python 运行时环境与依赖包，可在无 Python 环境的 Windows 电脑上直接分发和安装：
1. 双击 `HMFrameLoadKit_Setup.exe` 进行安装。
2. 安装程序默认会安装至 `%LOCALAPPDATA%\HMFrameLoadKit`，并在用户桌面创建 `HM Frame Load Kit` 快捷方式。
3. 打开程序后，即可根据 GUI 界面引导完成载荷模板创建、前处理中间文件生成以及求解文件生成。
