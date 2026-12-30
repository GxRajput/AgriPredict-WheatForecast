"""AgriPredict Wheat Forecast ML - central command-line menu.

Run:
    python main.py            (inside the project virtual environment)
    or double-click START_PROJECT.bat
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")


def run(script: str, *args: str) -> int:
    script_path = ROOT / script
    if not script_path.exists():
        print(f"Missing script: {script}")
        return 1
    cmd = [PY if Path(PY).exists() else sys.executable, str(script_path), *args]
    print("> " + " ".join(cmd))
    return subprocess.call(cmd, cwd=str(ROOT))


def show_progress() -> None:
    p = ROOT / "PROJECT_PROGRESS.md"
    if p.exists():
        print(p.read_text(encoding="utf-8")[:4000])
    else:
        print("PROJECT_PROGRESS.md not found.")
    st = ROOT / "Reports" / "Development" / "project_state.json"
    if st.exists():
        print(json.dumps(json.loads(st.read_text(encoding="utf-8")), indent=2)[:2500])


def menu() -> None:
    options = {
        "1": ("Environment Verification", "Scripts/verify_environment.py", []),
        "2": ("Source Discovery", "Machine_Learning/Data_Collection/Source_Discovery/source_registry.py", []),
        "3": ("Historical Data Collection", "Machine_Learning/Data_Collection/Web_Collectors/amis_collector.py", ["--market-id", "16", "--start", "2007-05-09", "--end", "today", "--workers", "1", "--reverse"]),
        "4": ("Latest Market Price Collection", "Machine_Learning/Automation/daily_update.py", ["--lookback-days", "7"]),
        "5": ("Dataset Validation", "Machine_Learning/Preprocessing/validate_dataset.py", []),
        "6": ("Data Cleaning / Preprocessing", "Machine_Learning/Preprocessing/preprocess.py", []),
        "7": ("Exploratory Data Analysis", "Machine_Learning/EDA/eda.py", []),
        "8": ("Feature Engineering", "Machine_Learning/Feature_Engineering/build_features.py", []),
        "9": ("Model Training", "Machine_Learning/Training/train.py", []),
        "10": ("Model Evaluation", "Machine_Learning/Evaluation/evaluate.py", []),
        "11": ("Seven-Day Forecast", "Machine_Learning/Inference/predict.py", ["--horizon", "7"]),
        "12": ("Thirty-Day Forecast", "Machine_Learning/Inference/predict.py", ["--horizon", "30"]),
        "13": ("Prediction Explanation", "Machine_Learning/Explainable_AI/explain.py", []),
        "14": ("Model Monitoring", "Machine_Learning/Monitoring/monitor.py", []),
        "15": ("Start Prediction API", "Prediction_Service/start_api.py", []),
        "16": ("Automatic Update", "Machine_Learning/Automation/daily_update.py", []),
        "17": ("Run All Tests", "Scripts/run_all_tests.py", []),
        "18": ("Generate Reports", "Scripts/generate_reports.py", []),
        "19": ("View Project Progress", None, []),
        "20": ("Exit", None, []),
    }
    while True:
        print("\n===== AgriPredict Wheat Forecast ML (Layyah Mandi) =====")
        for k, (label, _, _) in options.items():
            print(f"{k:>2}. {label}")
        choice = input("Select an option: ").strip()
        if choice == "20":
            print("Goodbye.")
            return
        if choice == "19":
            show_progress()
            continue
        if choice not in options:
            print("Invalid choice.")
            continue
        label, script, args = options[choice]
        if script is None:
            continue
        if not Path(PY).exists():
            print("Virtual environment not found. Run SETUP.bat first.")
            continue
        code = run(script, *args)
        print(f"[{label}] finished with exit code {code}")
        if choice == "15":
            return


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # allow non-interactive use: python main.py 9
        opts = {"1": "Scripts/verify_environment.py", "2": "Machine_Learning/Data_Collection/Source_Discovery/source_registry.py",
                "6": "Machine_Learning/Preprocessing/preprocess.py", "7": "Machine_Learning/EDA/eda.py",
                "8": "Machine_Learning/Feature_Engineering/build_features.py", "9": "Machine_Learning/Training/train.py",
                "13": "Machine_Learning/Explainable_AI/explain.py", "14": "Machine_Learning/Monitoring/monitor.py",
                "17": "Scripts/run_all_tests.py", "18": "Scripts/generate_reports.py"}
        sel = opts.get(sys.argv[1])
        if not sel:
            print("Unknown option for direct mode. Run without arguments for the menu.")
            raise SystemExit(2)
        raise SystemExit(run(sel))
    menu()
