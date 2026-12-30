"""Build portable release ZIP packages, SHA-256 checksums and backup manifest.

Run from the project root with the project virtual environment:
    .venv\\Scripts\\python.exe Scripts\\build_release_packages.py
"""
from __future__ import annotations

import hashlib
import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path

VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parents[1]
RELEASES = ROOT / "Releases"

GLOBAL_EXCLUDE_DIRS = {
    ".venv", ".git", ".freebuff", ".freebuff-cache", "Releases", "_probe",
    "__pycache__", ".pytest_cache", ".ipynb_checkpoints", "Logs",
}
GLOBAL_EXCLUDE_NAMES = {".env", "Thumbs.db", ".DS_Store"}
GLOBAL_EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".tmp", ".db-wal", ".db-shm"}


def _excluded(path: Path) -> bool:
    if path.name in GLOBAL_EXCLUDE_NAMES:
        return True
    if path.suffix.lower() in GLOBAL_EXCLUDE_SUFFIXES:
        return True
    if any(part in GLOBAL_EXCLUDE_DIRS for part in path.parts):
        return True
    return False


def add_path(zf: zipfile.ZipFile, rel: Path | str, arc: str | None = None) -> int:
    """Add a file or folder (relative to ROOT) to the ZIP. Returns file count."""
    src = ROOT / rel
    if not src.exists():
        return 0
    count = 0
    if src.is_file():
        target = (Path(arc) / src.name) if arc else Path(rel)
        zf.write(src, target.as_posix())
        return 1
    for item in sorted(src.rglob("*")):
        if item.is_dir() or _excluded(item.relative_to(ROOT)):
            continue
        target = (Path(arc) / item.relative_to(src)) if arc else item.relative_to(ROOT)
        zf.write(item, target.as_posix())
        count += 1
    return count


def checkpoint_db() -> None:
    db_path = ROOT / "Database" / "agripredict_wheat.db"
    if not db_path.exists():
        return
    con = sqlite3.connect(str(db_path))
    try:
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        con.close()


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build(name: str, groups: list[tuple[str, str | None]]) -> tuple[Path, int]:
    zip_path = RELEASES / f"AgriPredict_WheatForecast_ML_v{VERSION}_{name}.zip"
    files = 0
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rel, arc in groups:
            files += add_path(zf, rel, arc)
    bad = zipfile.ZipFile(zip_path).testzip()
    if bad is not None:
        raise RuntimeError(f"ZIP check failed for {zip_path}: {bad}")
    print(f"{zip_path.name}: {files} files, {zip_path.stat().st_size / 1024:.1f} KB")
    return zip_path, files


def main() -> None:
    RELEASES.mkdir(exist_ok=True)
    checkpoint_db()

    root_files = [
        ".editorconfig", ".env.example", ".gitignore",
        "CHANGELOG.md", "README.md", "START_HERE.md", "NEXT_ACTIONS.md",
        "PROJECT_CONTEXT.md", "PROJECT_PROGRESS.md",
        "FINAL_PROJECT_REPORT.md", "FINAL_TESTING_REPORT.md",
        "FINAL_COMPLETION_CHECKLIST.csv",
        "main.py", "requirements.txt", "requirements-lock.txt",
        "requirements-development.txt", "requirements-service.txt",
        "requirements-training.txt",
        "SETUP.bat", "START_PROJECT.bat", "CHECK_ENVIRONMENT.bat",
        "RUN_ALL_TESTS.bat", "RUN_API.bat", "RUN_DAILY_UPDATE.bat",
        "RUN_DATA_COLLECTION.bat", "RUN_DATA_VALIDATION.bat",
        "RUN_EVALUATION.bat", "RUN_PREDICTION.bat", "RUN_TRAINING.bat",
        "RUN_GUI.bat", "Dockerfile", ".dockerignore",
    ]

    packages: dict[str, list[tuple[str | None, str | None]]] = {
        "Source": [
            *[(f, None) for f in root_files],
            ("Config", None), ("Shared", None), ("Prediction_Service", None),
            ("Machine_Learning", "Machine_Learning"),
            ("Scripts", None), ("Tests", None), ("Deployment", None),
        ],
        "Runtime": [
            *[(f, None) for f in root_files],
            ("Config", None), ("Shared", None), ("Prediction_Service", None),
            ("Database/agripredict_wheat.db", None),
            ("Machine_Learning/Models", None),
            ("Machine_Learning/Inference", None),
            ("Machine_Learning/Feature_Engineering", None),
            ("Machine_Learning/Automation", None),
            ("Machine_Learning/Data/Processed", None),
            ("Machine_Learning/Data/Metadata", None),
            ("Deployment/DEPLOYMENT_GUIDE.md", None),
            ("Deployment/render.yaml", None),
        ],
        "Training": [
            *[(f, None) for f in root_files],
            ("Config", None), ("Shared", None), ("Database/agripredict_wheat.db", None),
            ("Machine_Learning", None), ("Scripts", None),
        ],
        "Documentation": [
            *[(f, None) for f in root_files],
            ("Documentation", None), ("Reports", None),
            ("Deployment/TASK_SCHEDULER_SETUP.md", None),
            ("Deployment/DEPLOYMENT_GUIDE.md", None),
            ("Deployment/render.yaml", None),
        ],
        "Testing": [
            *[(f, None) for f in root_files],
            ("Tests", None), ("Scripts", None), ("Reports/Testing", None),
            ("Reports/Environment", None), ("Config", None), ("Shared", None),
        ],
        "Android_Integration": [
            ("Android_Integration", "Android_Integration"),
            ("Documentation/12_api_documentation.md", "Documentation"),
            ("Documentation/13_react_native_integration.md", "Documentation"),
        ],
    }

    built: list[tuple[Path, int]] = []
    for name, groups in packages.items():
        built.append(build(name, groups))

    sums = []
    for zip_path, _ in built:
        sums.append(f"{sha256(zip_path)}  {zip_path.name}")
    (RELEASES / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8", newline="\n")

    backup_targets = [
        "Database/agripredict_wheat.db",
        "Machine_Learning/Models/Production/active_model.json",
        "Machine_Learning/Models/Production/production_config.json",
        "Machine_Learning/Models/Production/ridge_h7.joblib",
        "Machine_Learning/Models/Production/hist_gradient_boosting_h30.joblib",
        "requirements-lock.txt",
    ]
    lines = [
        "AgriPredict Wheat Forecast ML - Backup Manifest",
        f"Version: {VERSION}",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        "Project root: G:\\Machine Learning Model\\AgriPredict_WheatForecast_ML",
        "",
        "Files to copy for a full local backup (SHA-256 hashes):",
    ]
    for rel in backup_targets:
        p = ROOT / rel
        if p.exists():
            lines.append(f"{sha256(p)}  {rel}  ({p.stat().st_size} bytes)")
        else:
            lines.append(f"MISSING  {rel}")
    lines += [
        "",
        "Folders to copy for a full local backup:",
        "- Database/Backups/ (database backups)",
        "- Machine_Learning/Models/Production/ (active models)",
        "- Machine_Learning/Data/ (raw, processed, splits)",
        "- Reports/ and Documentation/ (evidence and docs)",
        "- .env (ONLY if you created it; never share or commit it)",
        "",
        "Restore steps:",
        "1. Stop the API and any running pipeline.",
        "2. Check the backup database opens: sqlite3 <file> 'PRAGMA integrity_check;'",
        "3. Copy the backup over Database/agripredict_wheat.db (keep old file as .bak).",
        "4. Run RUN_ALL_TESTS.bat and RUN_PREDICTION.bat.",
        "See Documentation/16_backup_restore_security.md for details.",
        "",
        "Release packages in this folder:",
    ]
    for zip_path, files in built:
        lines.append(f"{zip_path.name}  ({files} files, SHA-256 in SHA256SUMS.txt)")
    lines += [
        "",
        "Excluded from release packages: .venv, .git, .freebuff, _probe, Logs,",
        "Releases, __pycache__, .pytest_cache, .env and database WAL/SHM files.",
        "Packages are portable archives; re-create the virtual environment with SETUP.bat",
        "after extracting, because Python environments are machine-specific.",
    ]
    (RELEASES / "BACKUP_MANIFEST.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("Wrote SHA256SUMS.txt and BACKUP_MANIFEST.txt")


if __name__ == "__main__":
    main()
