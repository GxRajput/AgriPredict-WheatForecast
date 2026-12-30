"""Start the prediction API service (uvicorn)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Shared.config import API_HOST, API_PORT  # noqa: E402


def main() -> None:
    import uvicorn
    print(f"Starting AgriPredict Wheat Forecast API at http://{API_HOST}:{API_PORT}")
    print(f"  Web GUI : http://{API_HOST}:{API_PORT}/")
    print("  Auto daily update: " + ("ON" if __import__("os").getenv("AGRIPREDICT_AUTO_UPDATE", "0") == "1" else "OFF"))
    uvicorn.run("Prediction_Service.app:app", host=API_HOST, port=API_PORT, reload=False)


if __name__ == "__main__":
    main()
