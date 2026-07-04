from __future__ import annotations

import importlib.util
import subprocess
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Dependency:
    import_name: str
    package_spec: str
    display_name: str


RUNTIME_DEPENDENCIES = (
    Dependency("openpyxl", "openpyxl>=3.1.0", "openpyxl"),
    Dependency("yaml", "PyYAML>=6.0", "PyYAML"),
)


def missing_runtime_dependencies() -> list[Dependency]:
    """Return runtime packages not importable by the current Python."""
    missing: list[Dependency] = []
    for dependency in RUNTIME_DEPENDENCIES:
        if importlib.util.find_spec(dependency.import_name) is None:
            missing.append(dependency)
    return missing


def install_dependencies(dependencies: list[Dependency] | tuple[Dependency, ...] | None = None) -> str:
    """Install packages with the current Python interpreter."""
    targets = list(dependencies if dependencies is not None else missing_runtime_dependencies())
    if not targets:
        return "All runtime dependencies are already installed."

    cmd = [sys.executable, "-m", "pip", "install", *[item.package_spec for item in targets]]
    completed = subprocess.run(cmd, text=True, capture_output=True)
    output = "\n".join(part for part in (completed.stdout, completed.stderr) if part.strip())
    if completed.returncode != 0:
        raise RuntimeError(
            "Dependency installation failed.\n"
            f"Command: {' '.join(cmd)}\n"
            f"{output}"
        )
    return output or "Dependency installation completed."


def dependency_status_text() -> str:
    missing = missing_runtime_dependencies()
    if not missing:
        return "Ready: all runtime dependencies are installed."
    names = ", ".join(item.display_name for item in missing)
    return f"Missing runtime dependencies: {names}"
