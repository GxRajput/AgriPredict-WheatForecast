# AgriPredict Wheat Forecast ML - web GUI + API container
# Build (from project root, where models and database exist on disk):
#   docker build -t agripredict-wheat-forecast .
# Run:
#   docker run --rm -p 8000:8000 agripredict-wheat-forecast
# Then open http://127.0.0.1:8000/
FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    AGRIPREDICT_API_HOST=0.0.0.0

WORKDIR /app

COPY requirements.txt requirements-service.txt ./
RUN pip install --no-cache-dir -r requirements-service.txt

COPY Config ./Config
COPY Shared ./Shared
COPY Prediction_Service ./Prediction_Service
COPY Database/agripredict_wheat.db ./Database/agripredict_wheat.db
COPY Machine_Learning/Models ./Machine_Learning/Models
COPY Machine_Learning/Inference ./Machine_Learning/Inference
COPY Machine_Learning/Feature_Engineering ./Machine_Learning/Feature_Engineering
COPY Machine_Learning/Explainable_AI ./Machine_Learning/Explainable_AI
COPY Machine_Learning/Automation ./Machine_Learning/Automation
COPY Machine_Learning/Data/Processed ./Machine_Learning/Data/Processed
COPY Machine_Learning/Data/Metadata ./Machine_Learning/Data/Metadata
COPY Reports/Models/explanation_latest.json ./Reports/Models/explanation_latest.json
COPY Reports/Data/coverage_summary.json ./Reports/Data/coverage_summary.json
COPY RUN_GUI.bat ./RUN_GUI.bat

EXPOSE 8000
# Most hosts (Render, Railway, Hugging Face Spaces) provide PORT. Local Docker uses 8000.
CMD ["sh", "-c", "uvicorn Prediction_Service.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
