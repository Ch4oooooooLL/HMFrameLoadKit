from __future__ import annotations

import queue
import shutil
import sys
import threading
import tkinter as tk
import os
import json
import subprocess
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any, Callable

from .constants import DEFAULT_CONFIG
from .dependencies import dependency_status_text, install_dependencies, missing_runtime_dependencies


APP_TITLE = "车架载荷工具"


class FrameLoadApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("960x660")
        self.minsize(900, 600)
        apply_window_icon(self)

        self.message_queue: "queue.Queue[tuple[str, str]]" = queue.Queue()
        self.work_root = tk.StringVar(value="")
        self.template_out = tk.StringVar(value="")
        self.preprocess_xlsx = tk.StringVar(value="")
        self.preprocess_out = tk.StringVar(value="")
        self.generate_model = tk.StringVar(value="")
        self.mapping_csv = tk.StringVar(value="")
        self.generate_out = tk.StringVar(value="")
        app_state = load_gui_state()
        self.tcl_script_path = tk.StringVar(value=str(find_tcl_script_path()))
        self.hypermesh_path = tk.StringVar(value=str(app_state.get("hypermesh_path", "")))
        self.dependency_status = tk.StringVar(value="正在检查运行依赖...")
        self.dependency_lock = threading.Lock()

        config = DEFAULT_CONFIG
        self.load_node_start_id = tk.StringVar(value=str(config["ids"]["load_node_start_id"]))
        self.model_node_renumber_start_id = tk.StringVar(value=str(config["ids"]["model_node_renumber_start_id"]))
        self.rbe2_start_id = tk.StringVar(value=str(config["ids"]["rbe2_start_id"]))
        self.load_sid_start = tk.StringVar(value=str(config["ids"]["load_sid_start"]))
        self.spc_id = tk.StringVar(value=str(config["solver"]["spc_id"]))
        self.cid = tk.StringVar(value=str(config["solver"]["cid"]))
        self.coordinate_tolerance = tk.StringVar(value=str(config["validation"]["coordinate_tolerance"]))
        self.unit_coordinate = tk.StringVar(value=str(config["units"]["coordinate"]))
        self.unit_force = tk.StringVar(value=str(config["units"]["force"]))
        self.unit_moment = tk.StringVar(value=str(config["units"]["moment"]))
        self.coordinate_system = tk.StringVar(value=str(config["units"]["coordinate_system"]))
        self.displacement_h3d = tk.BooleanVar(value=bool(config["solver"]["output"]["displacement_h3d"]))
        self.stress_h3d = tk.BooleanVar(value=bool(config["solver"]["output"]["stress_h3d"]))

        self.work_root.trace_add("write", self._on_work_root_changed)

        self._build_style()
        self._build_ui()
        self.after(100, self._poll_messages)
        self.after(250, self.auto_install_dependencies)

    def _build_style(self) -> None:
        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        elif "xpnative" in style.theme_names():
            style.theme_use("xpnative")

        default_font = ("Microsoft YaHei UI", 9)
        header_font = ("Microsoft YaHei UI", 13, "bold")
        sub_font = ("Microsoft YaHei UI", 9, "bold")

        style.configure(".", font=default_font)
        style.configure("Header.TLabel", font=header_font, foreground="#111111")
        style.configure("Status.TLabel", font=("Microsoft YaHei UI", 9), foreground="#235a97")
        style.configure("Muted.TLabel", font=("Microsoft YaHei UI", 8), foreground="#555555")
        style.configure("TLabelframe.Label", font=sub_font, foreground="#111111")
        style.configure("TLabelframe", padding=8)
        style.configure("TButton", font=default_font, padding=4)
        style.configure("Action.TButton", font=("Microsoft YaHei UI", 9, "bold"), padding=(10, 4))

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=12)
        root.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(root)
        header.pack(fill=tk.X)
        ttk.Label(header, text=APP_TITLE, style="Header.TLabel").pack(side=tk.LEFT)
        ttk.Label(header, textvariable=self.dependency_status, style="Status.TLabel").pack(side=tk.RIGHT)

        notebook = ttk.Notebook(root)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(10, 8))
        notebook.add(self._build_workflow_tab(notebook), text="流程")
        notebook.add(self._build_settings_tab(notebook), text="设置")
        notebook.add(self._build_dependency_tab(notebook), text="依赖")

        log_frame = ttk.LabelFrame(root, text="日志")
        log_frame.pack(fill=tk.BOTH, expand=False)
        self.log_text = tk.Text(log_frame, height=9, wrap=tk.WORD, state=tk.DISABLED, font=("Consolas", 9))
        scroll = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0), pady=6)
        scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 6), pady=6)

    def _build_workflow_tab(self, parent: ttk.Notebook) -> ttk.Frame:
        tab = ttk.Frame(parent, padding=12)
        tab.columnconfigure(0, weight=1, uniform="workflow")
        tab.columnconfigure(1, weight=0)
        tab.columnconfigure(2, weight=1, uniform="workflow")
        tab.rowconfigure(1, weight=1)

        work_frame = ttk.LabelFrame(tab, text="0. 工作目录")
        work_frame.grid(row=0, column=0, columnspan=3, sticky=tk.EW, pady=(0, 12))
        ttk.Label(work_frame, text="流程开始前请先选择工作目录，所有输出和暂存导入文件都会放在该目录下。").grid(
            row=0, column=0, columnspan=3, sticky=tk.W, padx=6, pady=(4, 2)
        )
        self._path_row(work_frame, "工作目录", self.work_root, "dir", None, 1)
        work_frame.columnconfigure(1, weight=1)

        left_pane = ttk.Frame(tab)
        left_pane.grid(row=1, column=0, sticky=tk.NSEW, padx=(0, 10))
        left_pane.columnconfigure(0, weight=1)

        sep = ttk.Separator(tab, orient=tk.VERTICAL)
        sep.grid(row=1, column=1, sticky=tk.NS, pady=5)

        right_pane = ttk.Frame(tab)
        right_pane.grid(row=1, column=2, sticky=tk.NSEW, padx=(10, 0))
        right_pane.columnconfigure(0, weight=1)

        template_frame = ttk.LabelFrame(left_pane, text="1. 创建载荷模板")
        template_frame.grid(row=0, column=0, sticky=tk.EW, pady=(0, 12))
        self._readonly_row(template_frame, "模板输出", self.template_out, 0)
        ttk.Button(template_frame, text="创建模板", command=self.create_template, style="Action.TButton").grid(
            row=1, column=2, sticky=tk.E, padx=6, pady=(2, 8)
        )
        template_frame.columnconfigure(1, weight=1)

        preprocess_frame = ttk.LabelFrame(left_pane, text="2. 预处理 Excel")
        preprocess_frame.grid(row=1, column=0, sticky=tk.EW)
        self._path_row(preprocess_frame, "已填写模板", self.preprocess_xlsx, "file", [("Excel 工作簿", "*.xlsx")], 0)
        self._readonly_row(preprocess_frame, "CSV 输出目录", self.preprocess_out, 1)
        ttk.Button(preprocess_frame, text="运行预处理", command=self.run_preprocess, style="Action.TButton").grid(
            row=2, column=2, sticky=tk.E, padx=6, pady=(2, 8)
        )
        preprocess_frame.columnconfigure(1, weight=1)

        tcl_frame = ttk.LabelFrame(right_pane, text="3. HyperMesh 辅助脚本")
        tcl_frame.grid(row=0, column=0, sticky=tk.EW, pady=(0, 12))
        self._readonly_row(tcl_frame, "脚本路径", self.tcl_script_path, 0)
        self._path_row(
            tcl_frame,
            "HyperMesh 路径",
            self.hypermesh_path,
            "file",
            [("HyperMesh 可执行文件", "*.exe *.bat *.cmd"), ("所有文件", "*.*")],
            1,
        )
        ttk.Button(tcl_frame, text="启动 HyperMesh", command=self.launch_hypermesh, style="Action.TButton").grid(
            row=2, column=2, sticky=tk.E, padx=6, pady=(2, 8)
        )
        ttk.Label(
            tcl_frame,
            text="启动时会自动加载安装目录中的 Tcl 脚本，并读取当前工作目录 csv/load_points_for_hm.csv。",
            style="Muted.TLabel",
        ).grid(row=3, column=0, columnspan=3, sticky=tk.W, padx=6, pady=(0, 6))
        tcl_frame.columnconfigure(1, weight=1)

        generate_frame = ttk.LabelFrame(right_pane, text="4. 生成求解文件")
        generate_frame.grid(row=1, column=0, sticky=tk.EW)
        self._path_row(generate_frame, "模型 include", self.generate_model, "file", [("FEM 文件", "*.fem"), ("所有文件", "*.*")], 0)
        self._path_row(generate_frame, "映射 CSV", self.mapping_csv, "file", [("CSV 文件", "*.csv"), ("所有文件", "*.*")], 1)
        self._readonly_row(generate_frame, "求解文件目录", self.generate_out, 2)
        ttk.Button(generate_frame, text="生成 FEM 文件", command=self.run_generate, style="Action.TButton").grid(
            row=3, column=2, sticky=tk.E, padx=6, pady=(2, 8)
        )
        generate_frame.columnconfigure(1, weight=1)

        return tab

    def _build_settings_tab(self, parent: ttk.Notebook) -> ttk.Frame:
        tab = ttk.Frame(parent, padding=12)
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)

        id_frame = ttk.LabelFrame(tab, text="编号设置")
        id_frame.grid(row=0, column=0, sticky=tk.NSEW, padx=(0, 8), pady=(0, 10))
        self._entry_row(id_frame, "载荷节点起始 ID", self.load_node_start_id, 0)
        self._entry_row(id_frame, "模型节点重编号起始 ID", self.model_node_renumber_start_id, 1)
        self._entry_row(id_frame, "RBE2 起始 ID", self.rbe2_start_id, 2)
        self._entry_row(id_frame, "载荷 SID 起始值", self.load_sid_start, 3)
        id_frame.columnconfigure(1, weight=1)

        solver_frame = ttk.LabelFrame(tab, text="求解设置")
        solver_frame.grid(row=0, column=1, sticky=tk.NSEW, padx=(8, 0), pady=(0, 10))
        self._entry_row(solver_frame, "SPC ID", self.spc_id, 0)
        self._entry_row(solver_frame, "坐标系 CID", self.cid, 1)
        ttk.Checkbutton(solver_frame, text="输出位移 H3D", variable=self.displacement_h3d).grid(
            row=2, column=0, columnspan=2, sticky=tk.W, padx=6, pady=6
        )
        ttk.Checkbutton(solver_frame, text="输出应力 H3D", variable=self.stress_h3d).grid(
            row=3, column=0, columnspan=2, sticky=tk.W, padx=6, pady=6
        )
        solver_frame.columnconfigure(1, weight=1)

        unit_frame = ttk.LabelFrame(tab, text="单位与校验")
        unit_frame.grid(row=1, column=0, columnspan=2, sticky=tk.EW, pady=(0, 10))
        self._entry_row(unit_frame, "坐标单位", self.unit_coordinate, 0)
        self._entry_row(unit_frame, "力单位", self.unit_force, 1)
        self._entry_row(unit_frame, "力矩单位", self.unit_moment, 2)
        self._entry_row(unit_frame, "坐标系说明", self.coordinate_system, 3)
        self._entry_row(unit_frame, "坐标一致性容差", self.coordinate_tolerance, 4)
        unit_frame.columnconfigure(1, weight=1)

        buttons = ttk.Frame(tab)
        buttons.grid(row=2, column=0, columnspan=2, sticky=tk.E)
        ttk.Button(buttons, text="恢复默认设置", command=self.reset_settings).pack(side=tk.RIGHT)

        return tab

    def _build_dependency_tab(self, parent: ttk.Notebook) -> ttk.Frame:
        tab = ttk.Frame(parent, padding=10)
        info = "软件会使用当前 Python 环境安装模板、预处理和求解文件生成所需的运行依赖。"
        ttk.Label(tab, text=info, wraplength=820).pack(anchor=tk.W, pady=(0, 10))
        ttk.Label(tab, textvariable=self.dependency_status, style="Status.TLabel").pack(anchor=tk.W, pady=(0, 10))

        buttons = ttk.Frame(tab)
        buttons.pack(anchor=tk.W)
        ttk.Button(buttons, text="检查依赖", command=self.refresh_dependency_status).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(buttons, text="安装缺失依赖", command=self.install_missing_dependencies).pack(side=tk.LEFT)
        return tab

    def _entry_row(self, parent: ttk.Frame, label: str, variable: tk.StringVar, row: int) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, padx=6, pady=6)
        ttk.Entry(parent, textvariable=variable).grid(row=row, column=1, sticky=tk.EW, padx=6, pady=6)

    def _readonly_row(self, parent: ttk.LabelFrame, label: str, variable: tk.StringVar, row: int) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, padx=6, pady=6)
        ttk.Entry(parent, textvariable=variable, state="readonly").grid(row=row, column=1, sticky=tk.EW, padx=6, pady=6)

    def _path_row(
        self,
        parent: ttk.LabelFrame,
        label: str,
        variable: tk.StringVar,
        browse_kind: str,
        filetypes: list[tuple[str, str]] | None,
        row: int,
    ) -> None:
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky=tk.W, padx=6, pady=6)
        ttk.Entry(parent, textvariable=variable).grid(row=row, column=1, sticky=tk.EW, padx=6, pady=6)
        ttk.Button(
            parent,
            text="浏览...",
            command=lambda: self._browse(variable, browse_kind, filetypes),
        ).grid(row=row, column=2, sticky=tk.E, padx=6, pady=6)

    def _browse(
        self,
        variable: tk.StringVar,
        browse_kind: str,
        filetypes: list[tuple[str, str]] | None,
    ) -> None:
        current = variable.get().strip()
        if current:
            initial = str(Path(current).parent if browse_kind != "dir" else Path(current))
        else:
            initial = self.work_root.get().strip() or str(Path.cwd())
        if browse_kind == "dir":
            selected = filedialog.askdirectory(initialdir=initial)
        else:
            selected = filedialog.askopenfilename(
                initialdir=initial,
                filetypes=filetypes or [("所有文件", "*.*")],
            )
        if selected:
            variable.set(selected)

    def _log(self, message: str) -> None:
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, message.rstrip() + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def _poll_messages(self) -> None:
        while True:
            try:
                kind, message = self.message_queue.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                self._log(message)
            elif kind == "status":
                self.dependency_status.set(message)
            elif kind == "error":
                self._log(message)
                messagebox.showerror(APP_TITLE, message)
            elif kind == "info":
                self._log(message)
                messagebox.showinfo(APP_TITLE, message)
        self.after(100, self._poll_messages)

    def _run_background(self, title: str, action: Callable[[], str]) -> None:
        def worker() -> None:
            self.message_queue.put(("log", f"[开始] {title}"))
            try:
                result = action()
            except Exception as exc:
                self.message_queue.put(("error", str(exc)))
                return
            self.message_queue.put(("info", result))

        threading.Thread(target=worker, daemon=True).start()

    def _ensure_work_root(self) -> Path:
        value = self.work_root.get().strip()
        if not value:
            raise ValueError("请先选择工作目录。")
        root = Path(value).expanduser().resolve()
        root.mkdir(parents=True, exist_ok=True)
        for name in ("imports", "template", "csv", "deck", "config"):
            (root / name).mkdir(parents=True, exist_ok=True)
        return root

    def _settings_config(self) -> dict[str, Any]:
        try:
            return {
                "ids": {
                    "load_node_start_id": int(self.load_node_start_id.get().strip()),
                    "model_node_renumber_start_id": int(self.model_node_renumber_start_id.get().strip()),
                    "rbe2_start_id": int(self.rbe2_start_id.get().strip()),
                    "load_sid_start": int(self.load_sid_start.get().strip()),
                },
                "solver": {
                    "spc_id": int(self.spc_id.get().strip()),
                    "cid": int(self.cid.get().strip()),
                    "output": {
                        "displacement_h3d": bool(self.displacement_h3d.get()),
                        "stress_h3d": bool(self.stress_h3d.get()),
                    },
                },
                "units": {
                    "coordinate": self.unit_coordinate.get().strip() or "mm",
                    "force": self.unit_force.get().strip() or "N",
                    "moment": self.unit_moment.get().strip() or "Nmm",
                    "coordinate_system": self.coordinate_system.get().strip() or "global",
                },
                "validation": {
                    "coordinate_tolerance": float(self.coordinate_tolerance.get().strip()),
                },
            }
        except ValueError as exc:
            raise ValueError("设置页包含无效数字，请检查编号、求解和容差设置。") from exc

    def _save_config_snapshot(self, root: Path, config: dict[str, Any]) -> Path:
        path = root / "config" / "settings.yaml"
        path.write_text(dump_config_yaml(config), encoding="utf-8")
        return path

    def _copy_to_imports(self, source: str, root: Path, *, target_name: str | None = None) -> Path:
        src = Path(source).expanduser().resolve()
        if not src.exists():
            raise FileNotFoundError(f"导入文件不存在：{src}")
        target = root / "imports" / (target_name or src.name)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            if target.exists() and src.samefile(target):
                return target
        except OSError:
            pass
        shutil.copy2(src, target)
        return target

    def _on_work_root_changed(self, *_args: object) -> None:
        value = self.work_root.get().strip()
        if not value:
            return
        root = Path(value)
        self.template_out.set(str(root / "template" / "LoadTemplate.xlsx"))
        self.preprocess_out.set(str(root / "csv"))
        self.generate_out.set(str(root / "deck"))
        self.tcl_script_path.set(str(find_tcl_script_path()))
        if not self.preprocess_xlsx.get().strip():
            self.preprocess_xlsx.set(str(root / "template" / "LoadTemplate.xlsx"))

    def reset_settings(self) -> None:
        config = DEFAULT_CONFIG
        self.load_node_start_id.set(str(config["ids"]["load_node_start_id"]))
        self.model_node_renumber_start_id.set(str(config["ids"]["model_node_renumber_start_id"]))
        self.rbe2_start_id.set(str(config["ids"]["rbe2_start_id"]))
        self.load_sid_start.set(str(config["ids"]["load_sid_start"]))
        self.spc_id.set(str(config["solver"]["spc_id"]))
        self.cid.set(str(config["solver"]["cid"]))
        self.coordinate_tolerance.set(str(config["validation"]["coordinate_tolerance"]))
        self.unit_coordinate.set(str(config["units"]["coordinate"]))
        self.unit_force.set(str(config["units"]["force"]))
        self.unit_moment.set(str(config["units"]["moment"]))
        self.coordinate_system.set(str(config["units"]["coordinate_system"]))
        self.displacement_h3d.set(bool(config["solver"]["output"]["displacement_h3d"]))
        self.stress_h3d.set(bool(config["solver"]["output"]["stress_h3d"]))
        self._log("设置已恢复为默认值。")

    def launch_hypermesh(self) -> None:
        def action() -> str:
            root = self._ensure_work_root()
            config = self._settings_config()
            config_path = self._save_config_snapshot(root, config)
            tcl_path = find_tcl_script_path()
            if not tcl_path.exists():
                raise FileNotFoundError(f"未找到 HyperMesh Tcl 脚本：{tcl_path}")
            load_points_csv = root / "csv" / "load_points_for_hm.csv"
            if not load_points_csv.exists():
                raise FileNotFoundError(f"请先运行预处理，未找到：{load_points_csv}")
            hypermesh_value = self.hypermesh_path.get().strip()
            if not hypermesh_value:
                raise FileNotFoundError("请先选择 HyperMesh 程序路径。")
            hypermesh = Path(hypermesh_value).expanduser().resolve()
            if not hypermesh.is_file():
                raise FileNotFoundError(f"请先选择有效的 HyperMesh 程序路径：{hypermesh}")
            save_gui_state({"hypermesh_path": str(hypermesh)})
            env = os.environ.copy()
            env.update(
                {
                    "HMFLK_WORK_ROOT": str(root),
                    "HMFLK_LOAD_POINTS_CSV": str(load_points_csv),
                    "HMFLK_MAPPING_CSV": str(root / "csv" / "load_point_mapping.csv"),
                    "HMFLK_MODEL_NODE_RENUMBER_START_ID": str(config["ids"]["model_node_renumber_start_id"]),
                    "HMFLK_RBE2_START_ID": str(config["ids"]["rbe2_start_id"]),
                    "HMFLK_CONFIG_PATH": str(config_path),
                }
            )
            subprocess.Popen(build_hypermesh_command(hypermesh, tcl_path), cwd=str(root), env=env)
            return f"已启动 HyperMesh，并自动加载 Tcl 脚本：\n{tcl_path}"

        self._run_background("启动 HyperMesh", action)

    def refresh_dependency_status(self) -> None:
        self.dependency_status.set(dependency_status_text())
        self._log(self.dependency_status.get())

    def auto_install_dependencies(self) -> None:
        missing = missing_runtime_dependencies()
        if not missing:
            self.refresh_dependency_status()
            return
        names = ", ".join(item.display_name for item in missing)
        self._log(f"缺少运行依赖：{names}。正在自动安装...")
        self._install_dependencies(missing)

    def install_missing_dependencies(self) -> None:
        missing = missing_runtime_dependencies()
        if not missing:
            self.refresh_dependency_status()
            messagebox.showinfo(APP_TITLE, "运行依赖已经完整。")
            return
        self._install_dependencies(missing)

    def _install_dependencies(self, dependencies) -> None:
        def action() -> str:
            with self.dependency_lock:
                output = install_dependencies(dependencies)
            status = dependency_status_text()
            self.message_queue.put(("status", status))
            return output + "\n" + status

        self._run_background("安装依赖", action)

    def _ensure_dependencies_ready(self) -> None:
        missing = missing_runtime_dependencies()
        if not missing:
            return
        names = ", ".join(item.display_name for item in missing)
        self.message_queue.put(("log", f"运行流程前需要安装缺失依赖：{names}"))
        with self.dependency_lock:
            output = install_dependencies(missing)
        self.message_queue.put(("log", output))
        self.message_queue.put(("status", dependency_status_text()))

    def create_template(self) -> None:
        def action() -> str:
            root = self._ensure_work_root()
            self._ensure_dependencies_ready()
            from .template import create_template

            config = self._settings_config()
            config_path = self._save_config_snapshot(root, config)
            path = create_template(root / "template" / "LoadTemplate.xlsx", config)
            return f"模板已创建：\n{path}\n\n当前设置已记录：\n{config_path}"

        self._run_background("创建载荷模板", action)

    def run_preprocess(self) -> None:
        def action() -> str:
            root = self._ensure_work_root()
            self._ensure_dependencies_ready()
            from .preprocess import preprocess_workbook

            config = self._settings_config()
            config_path = self._save_config_snapshot(root, config)
            imported_xlsx = self._copy_to_imports(self.preprocess_xlsx.get().strip(), root)
            outputs = preprocess_workbook(
                imported_xlsx,
                root / "csv",
                config,
            )
            lines = [
                "预处理完成：",
                f"导入文件暂存：{imported_xlsx}",
                f"当前设置记录：{config_path}",
            ]
            lines.extend(f"{name}: {path}" for name, path in outputs.items())
            return "\n".join(lines)

        self._run_background("运行预处理", action)

    def run_generate(self) -> None:
        def action() -> str:
            root = self._ensure_work_root()
            self._ensure_dependencies_ready()
            from .fem_writer import generate_solver_deck

            config = self._settings_config()
            config_path = self._save_config_snapshot(root, config)
            imported_model = self._copy_to_imports(self.generate_model.get().strip(), root, target_name="model.fem")
            mapping_source = self.mapping_csv.get().strip()
            if mapping_source:
                imported_mapping = self._copy_to_imports(mapping_source, root, target_name="load_point_mapping.csv")
                shutil.copy2(imported_mapping, root / "csv" / "load_point_mapping.csv")
            else:
                imported_mapping = root / "csv" / "load_point_mapping.csv"
                if not imported_mapping.exists():
                    raise FileNotFoundError("请先选择映射 CSV，或将 load_point_mapping.csv 放到工作目录的 csv 子文件夹。")

            outputs = generate_solver_deck(
                root / "csv",
                imported_model,
                root / "deck",
                config,
            )
            lines = [
                "FEM 求解文件已生成：",
                f"模型文件暂存：{imported_model}",
                f"映射表：{imported_mapping}",
                f"当前设置记录：{config_path}",
            ]
            lines.extend(f"{name}: {path}" for name, path in outputs.items())
            return "\n".join(lines)

        self._run_background("生成 FEM 文件", action)


def main() -> int:
    app = FrameLoadApp()
    app.mainloop()
    return 0


def find_tcl_script_path() -> Path:
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / "hm_tcl" / "load_point_builder.tcl")
    candidates.append(Path.cwd() / "hm_tcl" / "load_point_builder.tcl")
    module_path = Path(__file__).resolve()
    candidates.extend(parent / "hm_tcl" / "load_point_builder.tcl" for parent in module_path.parents)
    for candidate in candidates:
        if candidate.exists():
            return candidate.resolve()
    return candidates[0].resolve()


def find_icon_path() -> Path | None:
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / "assets" / "HMFrameLoadKit.ico")
    module_path = Path(__file__).resolve()
    candidates.extend(parent / "assets" / "HMFrameLoadKit.ico" for parent in module_path.parents)
    for candidate in candidates:
        if candidate.exists():
            return candidate.resolve()
    return None


def apply_window_icon(window: tk.Tk) -> None:
    icon_path = find_icon_path()
    if not icon_path:
        return
    try:
        window.iconbitmap(str(icon_path))
    except tk.TclError:
        pass


def gui_state_path() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / "HMFrameLoadKit" / "gui_state.json"
    return Path.home() / "AppData" / "Local" / "HMFrameLoadKit" / "gui_state.json"


def load_gui_state() -> dict[str, Any]:
    path = gui_state_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_gui_state(values: dict[str, Any]) -> None:
    path = gui_state_path()
    state = load_gui_state()
    state.update(values)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def build_hypermesh_command(hypermesh: Path, tcl_path: Path) -> list[str]:
    if hypermesh.suffix.lower() in {".bat", ".cmd"}:
        return ["cmd", "/c", str(hypermesh), "-tcl", str(tcl_path)]
    return [str(hypermesh), "-tcl", str(tcl_path)]


def dump_config_yaml(config: dict[str, Any]) -> str:
    try:
        import yaml
    except ModuleNotFoundError:
        return minimal_yaml_dump(config)
    return yaml.safe_dump(config, allow_unicode=True, sort_keys=False)


def minimal_yaml_dump(value: Any, indent: int = 0) -> str:
    prefix = " " * indent
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            if isinstance(item, dict):
                lines.append(f"{prefix}{key}:")
                lines.append(minimal_yaml_dump(item, indent + 2).rstrip())
            else:
                lines.append(f"{prefix}{key}: {minimal_yaml_scalar(item)}")
        return "\n".join(lines) + "\n"
    return f"{prefix}{minimal_yaml_scalar(value)}\n"


def minimal_yaml_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return str(value)


if __name__ == "__main__":
    raise SystemExit(main())
