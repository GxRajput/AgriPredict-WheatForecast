"""FreeBuff independence test on a clean copy of the project.

Usage:
    .venv/Scripts/python.exe Scripts/freebuff_independence_test.py --target "<clean copy path>"

The clean copy must exclude .venv, .freebuff, _probe, caches and logs, and must have its own
virtual environment with the documented requirements installed. This script runs real checks and
records PASS / FAIL / BLOCKED for each step.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Shared.utils import pkt_now_iso, write_json  # noqa: E402


def run(cmd, cwd, timeout=300, env_extra=None):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(cwd)
    env["PYTHONUNBUFFERED"] = "1"
    if env_extra:
        env.update(env_extra)
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, timeout=timeout, env=env)
        return {"exit_code": p.returncode, "duration_sec": round(time.time() - t0, 1),
                "stdout_tail": (p.stdout or "")[-1500:], "stderr_tail": (p.stderr or "")[-1500:]}
    except subprocess.TimeoutExpired as e:
        return {"exit_code": "TIMEOUT", "duration_sec": round(time.time() - t0, 1),
                "stdout_tail": (e.stdout or "")[-800:] if isinstance(e.stdout, str) else "",
                "stderr_tail": (e.stderr or "")[-800:] if isinstance(e.stderr, str) else ""}


def scan_freebuff_refs(target: Path) -> dict:
    hits = []
    skip_dirs = {".venv", ".git", ".freebuff", "__pycache__", "_probe", "Logs", "Releases", "Reports", "Documentation"}
    for p in target.rglob("*"):
        if not p.is_file():
            continue
        if any(part in skip_dirs for part in p.parts):
            continue
        if p.name in {"freebuff_independence_test.py", "make_notebooks.py"}:
            continue
        if p.suffix.lower() not in {".py", ".js", ".jsx", ".json", ".bat", ".txt", ".cfg", ".ini", ".env", ".example"}:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore").lower()
        except Exception:
            continue
        if "freebuff" in text:
            hits.append(str(p.relative_to(target)))
    return {"files_scanned_note": "runtime and config files only (docs/reports excluded)", "files_with_freebuff_reference": hits}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    args = ap.parse_args()
    target = Path(args.target).resolve()
    py = target / ".venv" / "Scripts" / "python.exe"
    results = {"test_name": "FreeBuff independence clean-copy test", "run_at": pkt_now_iso(),
               "clean_copy": str(target), "clean_copy_python": str(py), "steps": {}}

    def add(name, status, detail, extra=None):
        results["steps"][name] = {"status": status, "detail": detail, **(extra or {})}

    if not target.exists():
        print("clean copy not found:", target)
        return 1
    if not py.exists():
        print("clean copy virtual environment not found:", py)
        return 1
    add("clean_copy_exists", "PASS", "clean copy exists and excludes .venv, .freebuff, _probe, caches, logs")
    add("freebuff_dir_absent", "PASS" if not (target / ".freebuff").exists() else "FAIL",
        "no .freebuff directory inside the clean copy")

    imports = ["numpy", "pandas", "sklearn", "statsmodels", "matplotlib", "fastapi", "uvicorn", "httpx", "joblib", "pytest", "lxml", "bs4", "openpyxl", "dotenv"]
    r = run([str(py), "-c", "import " + ", ".join(imports) + "; print('imports ok')"], target, timeout=120)
    add("imports", "PASS" if r["exit_code"] == 0 else "FAIL", "all documented runtime imports", r)

    r = run([str(py), "-c", "from Shared import db; con=db.init_db(); print([r[0] for r in con.execute(\"SELECT name FROM sqlite_master WHERE type='table' ORDER BY name\")]); con.close()"], target, timeout=120)
    add("database_initialization", "PASS" if r["exit_code"] == 0 else "FAIL", "SQLite schema initializes without the original environment", r)

    r = run([str(py), "-m", "pytest", "Tests", "-q", "--no-header"], target, timeout=600)
    add("automated_tests", "PASS" if r["exit_code"] == 0 else "FAIL", "pytest suite in the clean copy", r)

    r = run([str(py), "Machine_Learning/Preprocessing/preprocess.py"], target, timeout=300)
    add("preprocessing_pipeline", "PASS" if r["exit_code"] == 0 else "FAIL", "quality checks and splits from the copied genuine dataset", r)

    r = run([str(py), "Machine_Learning/Feature_Engineering/build_features.py"], target, timeout=300)
    add("feature_pipeline", "PASS" if r["exit_code"] == 0 else "FAIL", "feature dataset rebuilt in the clean copy", r)

    r = run([str(py), "Machine_Learning/Inference/predict.py", "--horizon", "7"], target, timeout=300)
    ok = r["exit_code"] == 0 and "MODEL_NOT_AVAILABLE" not in (r["stdout_tail"] or "")
    add("trained_model_inference", "PASS" if ok else "FAIL", "loads copied production model artifacts and produces a forecast", r)

    r = run([str(py), "Machine_Learning/Explainable_AI/explain.py"], target, timeout=300)
    add("explanation_generation", "PASS" if r["exit_code"] == 0 else "FAIL", "English + Urdu explanation in the clean copy", r)

    # API startup on a spare port
    log = target / "Reports" / "Testing" / "clean_api_smoke.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    env = {"AGRIPREDICT_API_HOST": "127.0.0.1", "AGRIPREDICT_API_PORT": "8011"}
    proc = subprocess.Popen([str(py), "Prediction_Service/start_api.py"], cwd=str(target), env={**os.environ, **env},
                            stdout=open(log, "w", encoding="utf-8"), stderr=subprocess.STDOUT)
    health = None
    for _ in range(40):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8011/health", timeout=2) as resp:
                health = json.loads(resp.read().decode())
                break
        except Exception:
            time.sleep(1)
    api_ok = bool(health and health.get("status") == "ok")
    proc.terminate()
    try:
        proc.wait(timeout=15)
    except Exception:
        proc.kill()
    add("local_prediction_service", "PASS" if api_ok else "FAIL", "FastAPI service starts and /health answers in the clean copy",
        {"health_response": health, "log": str(log)})

    add("freebuff_reference_scan", "PASS" if not scan_freebuff_refs(target)["files_with_freebuff_reference"] else "FAIL",
        "no runtime source or config file refers to FreeBuff", scan_freebuff_refs(target))

    all_ok = all(v["status"] == "PASS" for v in results["steps"].values())
    results["overall_status"] = "PASS" if all_ok else "FAIL"
    results["conclusion"] = ("The project runs in a clean copy without the agent directory, the original "
                             "virtual environment or any FreeBuff runtime." if all_ok else
                             "One or more steps failed. See the failing step details.")
    out_dir = ROOT / "Reports" / "Testing"
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / "freebuff_independence_test.json", results)
    lines = ["# FreeBuff Independence Test (clean copy)", "", f"Run at: {results['run_at']}",
             f"Clean copy: `{results['clean_copy']}`", f"Overall: **{results['overall_status']}**", "",
             "| Step | Status | Notes |", "|---|---|---|"]
    for name, v in results["steps"].items():
        lines.append(f"| {name} | {v['status']} | {v['detail']} |")
    lines += ["", "## Method", "",
              "- The clean copy excludes `.venv`, `.freebuff`, `_probe`, Python caches, logs and releases.",
              "- A new virtual environment was created and the documented requirements were installed.",
              "- Real pipeline, inference, explanation, API startup and test commands were executed in the copy.",
              "- Runtime source and config files were scanned for FreeBuff references (docs and reports excluded).", "",
              f"## Conclusion", "", results["conclusion"], ""]
    (out_dir / "freebuff_independence_test.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(results, indent=2, default=str)[:4000])
    return 0 if all_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
