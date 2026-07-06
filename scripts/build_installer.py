from __future__ import annotations

import argparse
import importlib.util
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path


APP_NAME = "HMFrameLoadKit"
INSTALLER_NAME = "HMFrameLoadKit_Setup"
PAYLOAD_ZIP_NAME = "HMFrameLoadKit_payload.zip"
PROJECT_ITEMS_FOR_INSTALL_DIR = (
    "assets",
    "config",
    "hm_tcl",
    "examples",
    "README.md",
    "requirements.txt",
    "spec.md",
)
SKIP_DIR_NAMES = {"__pycache__", ".pytest_cache", ".git", ".venv", "venv", "build", "dist"}
SKIP_FILE_SUFFIXES = {".pyc", ".pyo"}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def run_command(cmd: list[str], cwd: Path) -> None:
    print("[RUN] " + " ".join(str(part) for part in cmd))
    completed = subprocess.run(cmd, cwd=str(cwd), text=True)
    if completed.returncode != 0:
        raise RuntimeError(f"Command failed with exit code {completed.returncode}: {' '.join(cmd)}")


def ensure_pyinstaller(root: Path) -> None:
    if importlib.util.find_spec("PyInstaller") is not None:
        return
    print("[INFO] PyInstaller is missing. Installing build dependency with current Python...")
    run_command([sys.executable, "-m", "pip", "install", "pyinstaller>=6.0"], cwd=root)


def copy_ignore(_dir: str, names: list[str]) -> set[str]:
    ignored: set[str] = set()
    for name in names:
        path = Path(name)
        if path.name in SKIP_DIR_NAMES or path.suffix.lower() in SKIP_FILE_SUFFIXES:
            ignored.add(name)
    return ignored


def copy_visible_project_files(root: Path, app_dir: Path) -> None:
    for item in PROJECT_ITEMS_FOR_INSTALL_DIR:
        src = root / item
        dst = app_dir / item
        if not src.exists():
            print(f"[WARN] Missing project item, skipped: {src}")
            continue
        if src.is_dir():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=copy_ignore)
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def zip_directory(source_dir: Path, zip_path: Path) -> None:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in source_dir.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(source_dir).as_posix())


def build_app(root: Path) -> Path:
    icon_path = root / "assets" / "HMFrameLoadKit.ico"
    run_command(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--windowed",
            "--name",
            APP_NAME,
            "--icon",
            str(icon_path),
            "--hidden-import",
            "frame_strength_auto.template",
            "--hidden-import",
            "frame_strength_auto.preprocess",
            "--hidden-import",
            "frame_strength_auto.fem_writer",
            "--hidden-import",
            "openpyxl",
            "--hidden-import",
            "yaml",
            "scripts/gui_entry.py",
        ],
        cwd=root,
    )
    app_dir = root / "dist" / APP_NAME
    if not (app_dir / f"{APP_NAME}.exe").exists():
        raise FileNotFoundError(f"PyInstaller app executable not found in {app_dir}")
    copy_visible_project_files(root, app_dir)
    return app_dir


def build_installer(root: Path, payload_zip: Path, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    icon_path = root / "assets" / "HMFrameLoadKit.ico"
    run_command(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--onefile",
            "--windowed",
            "--name",
            INSTALLER_NAME,
            "--icon",
            str(icon_path),
            "--add-data",
            f"{icon_path};.",
            "--add-data",
            f"{payload_zip};.",
            "scripts/installer_runtime.py",
        ],
        cwd=root,
    )
    built = root / "dist" / f"{INSTALLER_NAME}.exe"
    if not built.exists():
        raise FileNotFoundError(f"Installer executable not found: {built}")
    final = output_dir / built.name
    shutil.copy2(built, final)
    return final


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build a self-contained HMFrameLoadKit Windows installer exe.")
    parser.add_argument("--output-dir", default="release", help="Folder for the final setup exe.")
    parser.add_argument("--skip-pyinstaller-install", action="store_true", help="Fail instead of installing PyInstaller if missing.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = project_root()
    try:
        if args.skip_pyinstaller_install and importlib.util.find_spec("PyInstaller") is None:
            raise RuntimeError("PyInstaller is not installed.")
        ensure_pyinstaller(root)
        app_dir = build_app(root)
        payload_dir = root / "build" / "installer_payload"
        payload_dir.mkdir(parents=True, exist_ok=True)
        payload_zip = payload_dir / PAYLOAD_ZIP_NAME
        zip_directory(app_dir, payload_zip)
        final = build_installer(root, payload_zip, root / args.output_dir)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    print(f"[OK] Installer built: {final}")
    print("[INFO] The setup exe remembers the last install folder and creates a desktop shortcut by default.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
