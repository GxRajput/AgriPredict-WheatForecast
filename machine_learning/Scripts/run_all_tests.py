"""Run the automated pytest suite and write a results summary."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")


def main() -> int:
    out_dir = ROOT / "Reports" / "Testing"
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [PY if Path(PY).exists() else sys.executable, "-m", "pytest", "-q", "Tests"]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    text = proc.stdout + "\n" + proc.stderr
    (out_dir / "pytest_results.txt").write_text(text, encoding="utf-8")
    summary = {
        "run_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "command": " ".join(cmd), "exit_code": proc.returncode,
        "status": "PASS" if proc.returncode == 0 else "FAIL",
        "tail": text.strip().splitlines()[-15:],
    }
    (out_dir / "pytest_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(text.strip()[-3000:])
    print("EXIT:", proc.returncode)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
