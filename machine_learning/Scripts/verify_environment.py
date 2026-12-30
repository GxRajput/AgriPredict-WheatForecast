"""STEP 01 environment verification. Writes JSON + Markdown reports."""
from __future__ import annotations

import importlib
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import psutil  # noqa: E402

from Shared.config import REPORTS  # noqa: E402

OUT_JSON = REPORTS / "Environment" / "system_verification.json"
OUT_MD = REPORTS / "Environment" / "system_verification.md"


def _cmd(args):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception as e:
        return f"error: {e}"


def _pkg_version(name):
    try:
        m = importlib.import_module(name)
        return getattr(m, "__version__", "installed")
    except Exception:
        return None


def check_connectivity(host: str, port: int = 80, timeout: float = 5.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


def main() -> int:
    vm = psutil.virtual_memory()
    disks = []
    for part in psutil.disk_partitions(all=False):
        try:
            u = psutil.disk_usage(part.mountpoint)
            disks.append({"drive": part.device, "mount": part.mountpoint, "total_gb": round(u.total / 1e9, 1),
                          "free_gb": round(u.free / 1e9, 1)})
        except Exception:
            pass
    info = {
        "checked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "project_root": str(ROOT),
        "os": {"system": platform.system(), "release": platform.release(), "version": platform.version(), "machine": platform.machine()},
        "cpu": {"name": platform.processor() or _cmd(["powershell.exe", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"]),
                "physical_cores": psutil.cpu_count(logical=False), "logical_cores": psutil.cpu_count(logical=True),
                "usage_percent": psutil.cpu_percent(interval=0.5)},
        "memory": {"total_gb": round(vm.total / 1e9, 2), "available_gb": round(vm.available / 1e9, 2), "percent_used": vm.percent},
        "disk": disks,
        "python": {"executable": sys.executable, "version": sys.version, "architecture": platform.architecture()[0],
                   "in_venv": sys.prefix != sys.base_prefix, "venv_path": str(ROOT / ".venv")},
        "git": {"version": _cmd(["git", "--version"]), "repo_initialized": (ROOT / ".git").exists()},
        "vscode": {"cli_version": _cmd(["code", "--version"]).splitlines()[0] if _cmd(["code", "--version"]) else None},
        "timezone": datetime.now().astimezone().tzname(),
        "connectivity": {"amis_punjab": check_connectivity("amis.pk", 80), "pypi": check_connectivity("pypi.org", 443)},
        "packages": {name: _pkg_version(mod) for name, mod in {
            "numpy": "numpy", "pandas": "pandas", "requests": "requests", "bs4": "bs4", "lxml": "lxml",
            "openpyxl": "openpyxl", "matplotlib": "matplotlib", "scipy": "scipy", "statsmodels": "statsmodels",
            "scikit-learn": "sklearn", "joblib": "joblib", "psutil": "psutil", "pytest": "pytest",
            "fastapi": "fastapi", "uvicorn": "uvicorn"}.items()},
        "capabilities": {
            "dedicated_gpu": "not required (CPU inference used)",
            "notes": "8 CPU threads max used by collectors; lightweight sklearn/statsmodels models chosen for CPU-only hardware.",
        },
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(info, indent=2), encoding="utf-8")
    md = [
        "# System and Environment Verification", "", f"Checked at: {info['checked_at']}", f"Project root: `{ROOT}`", "",
        "## Operating system", f"- {info['os']['system']} {info['os']['release']} ({info['os']['version']}), {info['os']['machine']}",
        "", "## CPU", f"- {info['cpu']['name']}", f"- Physical cores: {info['cpu']['physical_cores']}, logical cores: {info['cpu']['logical_cores']}",
        "", "## Memory", f"- Total: {info['memory']['total_gb']} GB, available: {info['memory']['available_gb']} GB ({100 - info['memory']['percent_used']:.0f}% free)",
        "", "## Disk", *[f"- {d['drive']} ({d['mount']}): {d['free_gb']} GB free of {d['total_gb']} GB" for d in disks],
        "", "## Python", f"- Executable: `{info['python']['executable']}`", f"- Version: {info['python']['version'].splitlines()[0]}",
        f"- Architecture: {info['python']['architecture']}", f"- Virtual environment active: {info['python']['in_venv']}",
        "", "## Tools", f"- Git: {info['git']['version']}", f"- VS Code CLI: {info['vscode']['cli_version']}", f"- Timezone: {info['timezone']}",
        "", "## Connectivity", f"- AMIS Punjab (amis.pk:80): {'reachable' if info['connectivity']['amis_punjab'] else 'not reachable right now'}",
        f"- PyPI (pypi.org:443): {'reachable' if info['connectivity']['pypi'] else 'not reachable right now'}",
        "", "## Installed Python packages", *[f"- {k}: {v or 'NOT INSTALLED'}" for k, v in info["packages"].items()],
        "", "## Notes", "- The target computer described in the brief was E: drive with 8 GB RAM; the actual computer used has no E: drive, so the project is created in the workspace drive (see PROJECT_CONTEXT.md).",
    ]
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Environment report written: {OUT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
