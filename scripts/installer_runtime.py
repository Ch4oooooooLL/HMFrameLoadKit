from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tkinter as tk
import zipfile
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


APP_NAME = "HMFrameLoadKit"
SHORTCUT_NAME = "HM Frame Load Kit.lnk"
APP_EXE_NAME = "HMFrameLoadKit.exe"
PAYLOAD_ZIP_NAME = "HMFrameLoadKit_payload.zip"
ICON_NAME = "HMFrameLoadKit.ico"
STATE_DIR_NAME = "HMFrameLoadKitInstaller"
STATE_FILE_NAME = "install_state.json"


def bundle_dir() -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent


def default_install_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / APP_NAME
    return Path.home() / "AppData" / "Local" / APP_NAME


def installer_state_path() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / STATE_DIR_NAME / STATE_FILE_NAME
    return Path.home() / "AppData" / "Local" / STATE_DIR_NAME / STATE_FILE_NAME


def load_saved_install_dir() -> Path:
    state_path = installer_state_path()
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        install_dir = data.get("install_dir")
    except (OSError, json.JSONDecodeError):
        install_dir = None
    if install_dir:
        return Path(install_dir).expanduser()
    return default_install_dir()


def save_install_state(install_dir: Path) -> None:
    state_path = installer_state_path()
    state_path.parent.mkdir(parents=True, exist_ok=True)
    data = {"install_dir": str(install_dir)}
    state_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def default_desktop_dir() -> Path:
    return Path.home() / "Desktop"


def powershell_literal(value: Path | str) -> str:
    text = str(value)
    return "'" + text.replace("'", "''") + "'"


def run_command(cmd: list[str]) -> None:
    completed = subprocess.run(cmd, text=True)
    if completed.returncode != 0:
        raise RuntimeError(f"Command failed with exit code {completed.returncode}: {' '.join(cmd)}")


def create_desktop_shortcut(install_dir: Path, desktop_dir: Path) -> Path:
    desktop_dir.mkdir(parents=True, exist_ok=True)
    shortcut = desktop_dir / SHORTCUT_NAME
    target = install_dir / APP_EXE_NAME
    icon = install_dir / "assets" / ICON_NAME
    icon_location = icon if icon.exists() else target
    ps_script = f"""
$ShortcutPath = {powershell_literal(shortcut)}
$TargetPath = {powershell_literal(target)}
$WorkingDirectory = {powershell_literal(install_dir)}
$IconLocation = {powershell_literal(icon_location)}
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $TargetPath
$Shortcut.WorkingDirectory = $WorkingDirectory
$Shortcut.Description = '车架载荷工具'
$Shortcut.IconLocation = $IconLocation
$Shortcut.Save()
"""
    with tempfile.NamedTemporaryFile("w", suffix=".ps1", encoding="utf-8", delete=False) as fp:
        fp.write(ps_script)
        ps_path = Path(fp.name)
    try:
        run_command(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps_path)])
    finally:
        try:
            ps_path.unlink()
        except OSError:
            pass
    return shortcut


def safe_extract(zip_path: Path, install_dir: Path) -> None:
    install_root = install_dir.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            target = (install_dir / info.filename).resolve()
            if target != install_root and install_root not in target.parents:
                raise RuntimeError(f"Unsafe path in installer payload: {info.filename}")
        zf.extractall(install_dir)


def install(install_dir: Path, desktop_dir: Path, *, no_shortcut: bool = False) -> None:
    payload_zip = bundle_dir() / PAYLOAD_ZIP_NAME
    if not payload_zip.exists():
        raise FileNotFoundError(f"Installer payload not found: {payload_zip}")

    print(f"[INFO] 安装到：{install_dir}")
    if install_dir.exists():
        shutil.rmtree(install_dir)
    install_dir.mkdir(parents=True, exist_ok=True)
    safe_extract(payload_zip, install_dir)

    app_exe = install_dir / APP_EXE_NAME
    if not app_exe.exists():
        raise FileNotFoundError(f"Installed app executable not found: {app_exe}")

    if not no_shortcut:
        shortcut = create_desktop_shortcut(install_dir, desktop_dir)
        print(f"[OK] 已创建桌面快捷方式：{shortcut}")
    save_install_state(install_dir)
    print(f"[OK] 已安装 {APP_NAME}: {app_exe}")


class InstallerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("车架载荷工具安装程序")
        self.geometry("650x260")
        self.minsize(600, 240)
        self.install_dir = tk.StringVar(value=str(load_saved_install_dir()))
        self.create_shortcut = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="准备安装。")
        self._apply_icon()
        self._build_style()
        self._build_ui()

    def _apply_icon(self) -> None:
        icon = bundle_dir() / ICON_NAME
        if not icon.exists():
            return
        try:
            self.iconbitmap(str(icon))
        except tk.TclError:
            pass

    def _build_style(self) -> None:
        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        elif "xpnative" in style.theme_names():
            style.theme_use("xpnative")
        style.configure(".", font=("Microsoft YaHei UI", 9))
        style.configure("Header.TLabel", font=("Microsoft YaHei UI", 13, "bold"))
        style.configure("Status.TLabel", foreground="#1f4e79")

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=14)
        root.pack(fill=tk.BOTH, expand=True)

        ttk.Label(root, text="车架载荷工具安装程序", style="Header.TLabel").pack(anchor=tk.W)
        ttk.Label(
            root,
            text="为当前 Windows 用户安装离线 GUI 程序，无需管理员权限。安装程序会记住本次安装位置，后续更新默认安装到同一文件夹。",
            wraplength=600,
        ).pack(anchor=tk.W, pady=(8, 12))

        path_frame = ttk.LabelFrame(root, text="安装文件夹")
        path_frame.pack(fill=tk.X)
        ttk.Entry(path_frame, textvariable=self.install_dir).grid(row=0, column=0, sticky=tk.EW, padx=8, pady=8)
        ttk.Button(path_frame, text="浏览...", command=self.browse_install_dir).grid(row=0, column=1, padx=8, pady=8)
        path_frame.columnconfigure(0, weight=1)

        ttk.Checkbutton(root, text="创建桌面快捷方式", variable=self.create_shortcut).pack(anchor=tk.W, pady=(10, 8))
        ttk.Label(root, textvariable=self.status, style="Status.TLabel").pack(anchor=tk.W)

        buttons = ttk.Frame(root)
        buttons.pack(fill=tk.X, pady=(14, 0))
        ttk.Button(buttons, text="安装", command=self.install_now).pack(side=tk.RIGHT, padx=(8, 0))
        ttk.Button(buttons, text="取消", command=self.destroy).pack(side=tk.RIGHT)

    def browse_install_dir(self) -> None:
        selected = filedialog.askdirectory(initialdir=str(Path(self.install_dir.get()).parent))
        if selected:
            self.install_dir.set(selected)

    def install_now(self) -> None:
        install_dir = Path(self.install_dir.get()).expanduser().resolve()
        if install_dir.anchor == str(install_dir):
            messagebox.showerror("车架载荷工具安装程序", "请选择一个文件夹，不能直接选择磁盘根目录。")
            return
        if install_dir.exists() and any(install_dir.iterdir()):
            answer = messagebox.askyesno(
                "车架载荷工具安装程序",
                f"安装文件夹已存在，更新安装会替换该文件夹内容：\n{install_dir}\n\n是否继续？",
            )
            if not answer:
                return
        try:
            self.status.set("正在安装...")
            self.update_idletasks()
            install(install_dir, default_desktop_dir(), no_shortcut=not self.create_shortcut.get())
        except Exception as exc:
            self.status.set("安装失败。")
            messagebox.showerror("车架载荷工具安装程序", str(exc))
            return
        self.status.set("安装完成。")
        messagebox.showinfo("车架载荷工具安装程序", f"安装完成：\n{install_dir}")
        self.destroy()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Install HMFrameLoadKit for the current user.")
    parser.add_argument("--install-dir", default=str(load_saved_install_dir()), help="User-writable install folder.")
    parser.add_argument("--desktop-dir", default=str(default_desktop_dir()), help="Desktop folder for shortcut.")
    parser.add_argument("--no-shortcut", action="store_true", help="Do not create a desktop shortcut.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if argv is None:
        argv = sys.argv[1:]
    if not argv:
        app = InstallerApp()
        app.mainloop()
        return 0
    try:
        install(
            Path(args.install_dir).expanduser().resolve(),
            Path(args.desktop_dir).expanduser().resolve(),
            no_shortcut=args.no_shortcut,
        )
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
