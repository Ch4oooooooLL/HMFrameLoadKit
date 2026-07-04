from __future__ import annotations

import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from .dependencies import dependency_status_text, install_dependencies, missing_runtime_dependencies


class FrameLoadApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("HM Frame Load Kit")
        self.geometry("900x620")
        self.minsize(820, 560)

        self.message_queue: "queue.Queue[tuple[str, str]]" = queue.Queue()
        self.template_out = tk.StringVar(value=str(Path("examples") / "LoadTemplate.xlsx"))
        self.preprocess_xlsx = tk.StringVar(value=str(Path("examples") / "LoadTemplate.xlsx"))
        self.preprocess_out = tk.StringVar(value="intermediate")
        self.generate_workdir = tk.StringVar(value="intermediate")
        self.generate_model = tk.StringVar(value="model.fem")
        self.generate_out = tk.StringVar(value="generated")
        self.config_path = tk.StringVar(value="")
        self.tcl_script_path = tk.StringVar(value=str(find_tcl_script_path()))
        self.dependency_status = tk.StringVar(value="Checking dependencies...")
        self.dependency_lock = threading.Lock()

        # Add callbacks to automatically chain input/output fields for user convenience
        self.template_out.trace_add("write", self._on_template_out_changed)
        self.preprocess_out.trace_add("write", self._on_preprocess_out_changed)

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
            
        # Configure modern, native Windows font styling
        default_font = ("Segoe UI", 9)
        header_font = ("Segoe UI", 12, "bold")
        sub_font = ("Segoe UI", 9, "bold")
        
        style.configure(".", font=default_font)
        style.configure("Header.TLabel", font=header_font, foreground="#111111")
        style.configure("Status.TLabel", font=("Segoe UI", 9, "italic"), foreground="#2b579a")
        
        # LabelFrame configurations
        style.configure("TLabelframe.Label", font=sub_font, foreground="#111111")
        style.configure("TLabelframe", padding=8)
        
        # Buttons padding and fonts
        style.configure("TButton", font=default_font, padding=4)
        style.configure("Action.TButton", font=("Segoe UI", 9, "bold"), padding=(10, 4))

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=12)
        root.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(root)
        header.pack(fill=tk.X)
        ttk.Label(header, text="HM Frame Load Kit", style="Header.TLabel").pack(side=tk.LEFT)
        ttk.Label(header, textvariable=self.dependency_status, style="Status.TLabel").pack(side=tk.RIGHT)

        notebook = ttk.Notebook(root)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(10, 8))
        notebook.add(self._build_workflow_tab(notebook), text="Pre/Post Process")
        notebook.add(self._build_dependency_tab(notebook), text="Dependencies")

        log_frame = ttk.LabelFrame(root, text="Log")
        log_frame.pack(fill=tk.BOTH, expand=False)
        self.log_text = tk.Text(log_frame, height=9, wrap=tk.WORD, state=tk.DISABLED, font=("Consolas", 9))
        scroll = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0), pady=6)
        scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 6), pady=6)

    def _build_workflow_tab(self, parent: ttk.Notebook) -> ttk.Frame:
        tab = ttk.Frame(parent, padding=12)
        
        # Configure columns: Col 0 (Left Step 1 & 2), Col 1 (Separator), Col 2 (Right Step 3 & 4)
        tab.columnconfigure(0, weight=1, uniform="group1")
        tab.columnconfigure(1, weight=0) # separator
        tab.columnconfigure(2, weight=1, uniform="group1")
        
        # Row 0: Config Frame (spans across all columns)
        config_frame = ttk.LabelFrame(tab, text="Optional Config")
        config_frame.grid(row=0, column=0, columnspan=3, sticky=tk.EW, pady=(0, 12))
        self._path_row(config_frame, "YAML Config Path", self.config_path, "file", [("YAML", "*.yaml *.yml"), ("All files", "*.*")], 0)
        config_frame.columnconfigure(1, weight=1)
        
        # Row 1 Column 0: Left Column (Pre-HM Workflow)
        left_pane = ttk.Frame(tab)
        left_pane.grid(row=1, column=0, sticky=tk.NSEW, padx=(0, 10))
        left_pane.columnconfigure(0, weight=1)
        
        # Row 1 Column 1: Vertical Separator
        sep = ttk.Separator(tab, orient=tk.VERTICAL)
        sep.grid(row=1, column=1, sticky=tk.NS, pady=5)
        
        # Row 1 Column 2: Right Column (Post-HM Workflow)
        right_pane = ttk.Frame(tab)
        right_pane.grid(row=1, column=2, sticky=tk.NSEW, padx=(10, 0))
        right_pane.columnconfigure(0, weight=1)
        
        # Step 1: Create Template
        template_frame = ttk.LabelFrame(left_pane, text="1. Create Load Template")
        template_frame.grid(row=0, column=0, sticky=tk.EW, pady=(0, 12))
        self._path_row(template_frame, "Template Output", self.template_out, "save", [("Excel workbook", "*.xlsx")], 0)
        ttk.Button(template_frame, text="Create Template", command=self.create_template, style="Action.TButton").grid(row=1, column=2, sticky=tk.E, padx=6, pady=(2, 8))
        template_frame.columnconfigure(1, weight=1)
        
        # Step 2: Preprocess Workbook
        preprocess_frame = ttk.LabelFrame(left_pane, text="2. Preprocess Workbook")
        preprocess_frame.grid(row=1, column=0, sticky=tk.EW)
        self._path_row(preprocess_frame, "Filled Workbook", self.preprocess_xlsx, "file", [("Excel workbook", "*.xlsx")], 0)
        self._path_row(preprocess_frame, "CSV Output Folder", self.preprocess_out, "dir", None, 1)
        ttk.Button(preprocess_frame, text="Run Preprocess", command=self.run_preprocess, style="Action.TButton").grid(row=2, column=2, sticky=tk.E, padx=6, pady=(2, 8))
        preprocess_frame.columnconfigure(1, weight=1)
        
        # Step 3: HyperMesh Tcl Helper
        tcl_frame = ttk.LabelFrame(right_pane, text="3. HyperMesh Tcl Tool")
        tcl_frame.grid(row=0, column=0, sticky=tk.EW, pady=(0, 12))
        ttk.Label(tcl_frame, text="Tcl Script Path").grid(row=0, column=0, sticky=tk.W, padx=6, pady=6)
        ttk.Entry(tcl_frame, textvariable=self.tcl_script_path, state="readonly").grid(row=0, column=1, sticky=tk.EW, padx=6, pady=6)
        ttk.Button(tcl_frame, text="Copy Path", command=self.copy_tcl_script_path).grid(row=0, column=2, sticky=tk.E, padx=6, pady=6)
        note_lbl = ttk.Label(tcl_frame, text="Note: Run this script inside HyperMesh to create RBE2 elements.", font=("Segoe UI", 8, "italic"), foreground="#555555")
        note_lbl.grid(row=1, column=0, columnspan=3, sticky=tk.W, padx=6, pady=(0, 6))
        tcl_frame.columnconfigure(1, weight=1)
        
        # Step 4: Generate Solver Deck
        generate_frame = ttk.LabelFrame(right_pane, text="4. Generate Solver Deck")
        generate_frame.grid(row=1, column=0, sticky=tk.EW)
        self._path_row(generate_frame, "Work Folder", self.generate_workdir, "dir", None, 0)
        self._path_row(generate_frame, "model.fem Path", self.generate_model, "file", [("FEM files", "*.fem"), ("All files", "*.*")], 1)
        self._path_row(generate_frame, "Deck Output Folder", self.generate_out, "dir", None, 2)
        ttk.Button(generate_frame, text="Generate FEM Deck", command=self.run_generate, style="Action.TButton").grid(row=3, column=2, sticky=tk.E, padx=6, pady=(2, 8))
        generate_frame.columnconfigure(1, weight=1)
        
        return tab

    def _build_dependency_tab(self, parent: ttk.Notebook) -> ttk.Frame:
        tab = ttk.Frame(parent, padding=10)
        info = (
            "The GUI uses the current Python interpreter to install runtime packages needed by "
            "template, preprocess, and generate."
        )
        ttk.Label(tab, text=info, wraplength=760).pack(anchor=tk.W, pady=(0, 10))
        ttk.Label(tab, textvariable=self.dependency_status, style="Status.TLabel").pack(anchor=tk.W, pady=(0, 10))

        buttons = ttk.Frame(tab)
        buttons.pack(anchor=tk.W)
        ttk.Button(buttons, text="Check Dependencies", command=self.refresh_dependency_status).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(buttons, text="Install Missing Dependencies", command=self.install_missing_dependencies).pack(side=tk.LEFT)
        return tab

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
            text="Browse...",
            command=lambda: self._browse(variable, browse_kind, filetypes),
        ).grid(row=row, column=2, sticky=tk.E, padx=6, pady=6)

    def _browse(
        self,
        variable: tk.StringVar,
        browse_kind: str,
        filetypes: list[tuple[str, str]] | None,
    ) -> None:
        current = variable.get().strip()
        initial = str(Path(current).parent) if current else str(Path.cwd())
        if browse_kind == "dir":
            selected = filedialog.askdirectory(initialdir=initial)
        elif browse_kind == "save":
            selected = filedialog.asksaveasfilename(
                initialdir=initial,
                defaultextension=".xlsx",
                filetypes=filetypes or [("All files", "*.*")],
            )
        else:
            selected = filedialog.askopenfilename(
                initialdir=initial,
                filetypes=filetypes or [("All files", "*.*")],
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
                messagebox.showerror("HM Frame Load Kit", message)
            elif kind == "info":
                self._log(message)
                messagebox.showinfo("HM Frame Load Kit", message)
        self.after(100, self._poll_messages)

    def _run_background(self, title: str, action: Callable[[], str]) -> None:
        def worker() -> None:
            self.message_queue.put(("log", f"[START] {title}"))
            try:
                result = action()
            except Exception as exc:  # GUI boundary: show user-facing error instead of crashing Tk.
                self.message_queue.put(("error", str(exc)))
                return
            self.message_queue.put(("info", result))

        threading.Thread(target=worker, daemon=True).start()

    def _config_or_none(self) -> str | None:
        value = self.config_path.get().strip()
        return value or None

    def copy_tcl_script_path(self) -> None:
        path = find_tcl_script_path()
        self.tcl_script_path.set(str(path))
        if not path.exists():
            messagebox.showerror("HM Frame Load Kit", f"Tcl script was not found:\n{path}")
            return
        self.clipboard_clear()
        self.clipboard_append(str(path))
        self.update()
        self._log(f"Copied Tcl script path: {path}")
        messagebox.showinfo("HM Frame Load Kit", "Tcl script path copied to clipboard.")

    def refresh_dependency_status(self) -> None:
        self.dependency_status.set(dependency_status_text())
        self._log(self.dependency_status.get())

    def auto_install_dependencies(self) -> None:
        missing = missing_runtime_dependencies()
        if not missing:
            self.refresh_dependency_status()
            return
        names = ", ".join(item.display_name for item in missing)
        self._log(f"Missing runtime dependencies: {names}. Installing automatically...")
        self._install_dependencies(missing)

    def install_missing_dependencies(self) -> None:
        missing = missing_runtime_dependencies()
        if not missing:
            self.refresh_dependency_status()
            messagebox.showinfo("HM Frame Load Kit", "All runtime dependencies are already installed.")
            return
        self._install_dependencies(missing)

    def _install_dependencies(self, dependencies) -> None:
        def action() -> str:
            with self.dependency_lock:
                output = install_dependencies(dependencies)
            status = dependency_status_text()
            self.message_queue.put(("status", status))
            return output + "\n" + status

        self._run_background("Install dependencies", action)

    def _ensure_dependencies_ready(self) -> None:
        missing = missing_runtime_dependencies()
        if not missing:
            return
        names = ", ".join(item.display_name for item in missing)
        self.message_queue.put(("log", f"Installing missing runtime dependencies before running workflow: {names}"))
        with self.dependency_lock:
            output = install_dependencies(missing)
        self.message_queue.put(("log", output))
        self.message_queue.put(("status", dependency_status_text()))

    def create_template(self) -> None:
        def action() -> str:
            self._ensure_dependencies_ready()
            from .template import create_template

            path = create_template(self.template_out.get().strip())
            return f"Template written:\n{path}"

        self._run_background("Create template", action)

    def run_preprocess(self) -> None:
        def action() -> str:
            self._ensure_dependencies_ready()
            from .preprocess import preprocess_workbook

            outputs = preprocess_workbook(
                self.preprocess_xlsx.get().strip(),
                self.preprocess_out.get().strip(),
                self._config_or_none(),
            )
            return "Preprocess completed:\n" + "\n".join(f"{name}: {path}" for name, path in outputs.items())

        self._run_background("Run preprocess", action)

    def run_generate(self) -> None:
        def action() -> str:
            self._ensure_dependencies_ready()
            from .fem_writer import generate_solver_deck

            outputs = generate_solver_deck(
                self.generate_workdir.get().strip(),
                self.generate_model.get().strip(),
                self.generate_out.get().strip(),
                self._config_or_none(),
            )
            return "FEM deck generation completed:\n" + "\n".join(f"{name}: {path}" for name, path in outputs.items())

        self._run_background("Generate FEM deck", action)

    def _on_template_out_changed(self, *args) -> None:
        val = self.template_out.get().strip()
        if val:
            self.preprocess_xlsx.set(val)

    def _on_preprocess_out_changed(self, *args) -> None:
        val = self.preprocess_out.get().strip()
        if val:
            self.generate_workdir.set(val)
            try:
                p = Path(val)
                self.generate_out.set(str(p.parent / "generated"))
            except Exception:
                self.generate_out.set(str(Path(val) / "generated"))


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


if __name__ == "__main__":
    raise SystemExit(main())
