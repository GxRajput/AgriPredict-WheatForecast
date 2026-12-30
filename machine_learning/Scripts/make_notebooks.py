"""Create Jupyter notebooks (local + Google Colab compatible) as valid .ipynb JSON."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB_LOCAL = ROOT / "Machine_Learning" / "Notebooks" / "Local"
NB_COLAB = ROOT / "Machine_Learning" / "Notebooks" / "Google_Colab"


def cell_md(text: str):
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def cell_code(text: str):
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": text.splitlines(keepends=True)}


def notebook(cells, kernel_name="agripredict_wheat"):
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "AgriPredict Wheat Forecast ML", "language": "python", "name": kernel_name},
            "language_info": {"name": "python", "version": "3.10.11"},
        },
        "nbformat": 4, "nbformat_minor": 5,
    }


def write(path: Path, nb):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    print("written", path.relative_to(ROOT))


def main():
    # 00 Environment verification
    nb00 = notebook([
        cell_md("# 00 · Environment Verification\n\nAgriPredict Wheat Forecast ML — check Python, libraries, folders, database, dataset, resources and scope rules."),
        cell_code("import os, sys, json, platform, importlib\nfrom pathlib import Path\nROOT = Path.cwd()\nwhile not (ROOT / 'Shared' / 'config.py').exists() and ROOT != ROOT.parent:\n    ROOT = ROOT.parent\nsys.path.insert(0, str(ROOT))\nprint('Project root:', ROOT)\nprint('Python:', sys.version.split()[0], platform.architecture()[0])\nprint('In virtualenv:', sys.prefix != sys.base_prefix, '|', sys.executable)"),
        cell_code("libs = ['numpy','pandas','scipy','sklearn','statsmodels','matplotlib','joblib','psutil','fastapi','requests','bs4']\nfor name in libs:\n    try:\n        m = importlib.import_module(name)\n        print(f'{name:12s}', getattr(m, '__version__', 'ok'))\n    except Exception as e:\n        print(f'{name:12s} MISSING: {e}')"),
        cell_code("import psutil\nvm = psutil.virtual_memory()\nprint('CPU logical cores:', psutil.cpu_count(logical=True))\nprint(f'RAM total: {vm.total/1e9:.2f} GB, available: {vm.available/1e9:.2f} GB')\nprint('Disk free (project drive): %.1f GB' % (psutil.disk_usage(str(ROOT)).free/1e9))"),
        cell_code("from Shared.config import TARGET_CROP, TARGET_MARKET, DISTRICT, PROVINCE, COUNTRY, HORIZONS, TARGET_UNIT, DB_PATH\nprint('Scope check -> crop:', TARGET_CROP, '| market:', TARGET_MARKET, '| district:', DISTRICT)\nprint('Horizons:', HORIZONS, '| unit:', TARGET_UNIT)\nassert TARGET_CROP == 'Wheat' and TARGET_MARKET == 'Layyah' and tuple(HORIZONS) == (7, 30)\nprint('Market and crop restriction: OK')"),
        cell_code("from Shared import db\ncon = db.init_db()\nprint('DB path:', DB_PATH, 'exists:', Path(DB_PATH).exists())\nprint('Tables:', len(con.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()))\nprint('Daily observations (target):', con.execute('SELECT COUNT(*) FROM daily_observations WHERE market_id=16 AND commodity_id=1').fetchone()[0])\nprint('Integrity:', con.execute('PRAGMA integrity_check').fetchone()[0])\ncon.close()"),
        cell_code("folders = ['Machine_Learning/Data/Raw','Machine_Learning/Data/Processed','Machine_Learning/Models/Production','Prediction_Service','Android_Integration','Reports','Documentation','Database']\nfor f in folders:\n    print(f'{f:42s}', 'OK' if (ROOT / f).exists() else 'MISSING')\nprocessed = ROOT / 'Machine_Learning/Data/Processed/layyah_wheat_daily_processed.csv'\nprint('Processed dataset exists:', processed.exists())\nfeatures = ROOT / 'Machine_Learning/Data/Processed/layyah_wheat_features.csv'\nprint('Feature dataset exists:', features.exists())"),
        cell_code("cfg = json.loads((ROOT / 'Config' / 'project_config.json').read_text(encoding='utf-8'))\nprint('Project config target:', cfg['target']['market'], '-', cfg['target']['crop'], '-', cfg['target']['unit'])\nprint('Source:', cfg['source']['url'])\nprint('Notebook environment verification finished successfully.')"),
    ])
    write(NB_LOCAL / "00_Environment_Verification.ipynb", nb00)

    nb01 = notebook([
        cell_md("# 01 · Data Preparation, Validation and EDA\n\nRuns preprocessing, dataset validation, feature engineering and EDA on the verified AMIS Layyah dataset."),
        cell_code("import sys, json\nfrom pathlib import Path\nROOT = Path.cwd()\nwhile not (ROOT / 'Shared' / 'config.py').exists() and ROOT != ROOT.parent:\n    ROOT = ROOT.parent\nsys.path.insert(0, str(ROOT))\nfrom Machine_Learning.Preprocessing.preprocess import run_preprocessing\nfrom Machine_Learning.Feature_Engineering.build_features import build_feature_dataset\nfrom Machine_Learning.EDA.eda import run_eda\nprint(run_preprocessing())\nprint(build_feature_dataset())\nstats = run_eda()\nstats['stationarity'], stats['autocorrelation_diff_lags']"),
        cell_code("import pandas as pd\nmeta = json.loads((ROOT / 'Machine_Learning/Data/Metadata/split_metadata.json').read_text())\nfor split in ('train', 'validation', 'test'):\n    print(split, meta[split])\ncoverage = pd.read_csv(ROOT / 'Reports/Data/coverage_yearwise.csv')\ncoverage"),
        cell_code("from IPython.display import Image, display\ndisplay(Image(filename=str(ROOT / 'Machine_Learning/EDA/Visualizations/price_history.png')))\ndisplay(Image(filename=str(ROOT / 'Machine_Learning/EDA/Visualizations/monthly_mean.png')))"),
    ])
    write(NB_LOCAL / "01_Data_Preparation_and_EDA.ipynb", nb01)

    nb02 = notebook([
        cell_md("# 02 · Model Training, Evaluation and Forecasting\n\nTrains baseline, Ridge (Model_01), Gradient Boosting (Model_02) and SARIMAX (Model_03), selects the winner per horizon on validation, locks it, and evaluates on the untouched test period."),
        cell_code("import sys, json\nfrom pathlib import Path\nROOT = Path.cwd()\nwhile not (ROOT / 'Shared' / 'config.py').exists() and ROOT != ROOT.parent:\n    ROOT = ROOT.parent\nsys.path.insert(0, str(ROOT))\nfrom Machine_Learning.Training.train import run_training\nresult = run_training()\nresult"),
        cell_code("from Machine_Learning.Evaluation.evaluate import main as eval_main\neval_main()\nfrom Machine_Learning.Explainable_AI.explain import run_explanation\nexp = run_explanation()\nprint(exp['text']['en'])\nprint(exp['text']['ur'])"),
        cell_code("from Machine_Learning.Inference.predict import generate_forecast\nf7 = generate_forecast(7)\nf30 = generate_forecast(30)\nprint('7-day:', f7['summary'], f7['trend'], f7['model_used'])\nprint('30-day:', f30['summary'], f30['trend'], f30['model_used'])\nprint('Warnings:', f7['warnings'])"),
        cell_code("from IPython.display import Image, display\nfor p in ['actual_vs_predicted_h7.png', 'actual_vs_predicted_h30.png']:\n    display(Image(filename=str(ROOT / 'Machine_Learning/Evaluation/Graphs' / p)))"),
    ])
    write(NB_LOCAL / "02_Model_Training_and_Evaluation.ipynb", nb02)

    # Colab notebook
    colab = notebook([
        cell_md("# AgriPredict Wheat Forecast ML — Google Colab notebook (optional free compute)\n\nUse this notebook only if local training is too slow. The whole project also runs locally on CPU.\n\n## Steps\n1. Zip the project folder on your laptop **without** `.venv` and agent-specific folders.\n2. Upload the zip to `/content/AgriPredict_WheatForecast_ML.zip` in Colab.\n3. Run the cells in order.\n4. Download the `Production` model artifacts and place them in `Machine_Learning/Models/Production/` on your laptop.\n\nThis notebook was written for the project but was **not executed in Colab** during development (no Colab run was performed)."),
        cell_code("!pip install -q numpy pandas scipy statsmodels scikit-learn matplotlib joblib psutil tzdata python-dotenv requests beautifulsoup4 lxml\nprint('dependencies installed')"),
        cell_code("import zipfile, os\nZIP = '/content/AgriPredict_WheatForecast_ML.zip'\nassert os.path.exists(ZIP), 'Upload the project zip first'\nwith zipfile.ZipFile(ZIP) as z:\n    z.extractall('/content')\nROOT = '/content/AgriPredict_WheatForecast_ML'\nassert os.path.exists(ROOT + '/Shared/config.py')\nos.chdir(ROOT)\nprint('project extracted to', ROOT)"),
        cell_code("# Optional: collect more AMIS history in Colab (slow: ~1 request per date)\n# !python Machine_Learning/Data_Collection/Web_Collectors/amis_collector.py --market-id 16 --start 2007-05-09 --end 2026-12-29 --workers 1 --reverse"),
        cell_code("!python Machine_Learning/Preprocessing/preprocess.py\n!python Machine_Learning/Preprocessing/validate_dataset.py\n!python Machine_Learning/Feature_Engineering/build_features.py\n!python Machine_Learning/EDA/eda.py"),
        cell_code("!python Machine_Learning/Training/train.py"),
        cell_code("import json, glob\ncfg = json.load(open('Machine_Learning/Models/Production/production_config.json'))\nprint('Winners:', cfg['winners'])\nprint('Test metrics:', cfg['test_metrics'])"),
        cell_code("# Package trained artifacts for download\n!zip -r /content/AgriPredict_Production_Models.zip Machine_Learning/Models/Production Machine_Learning/Evaluation/Metrics Machine_Learning/Data/Metadata\nfrom google.colab import files\nfiles.download('/content/AgriPredict_Production_Models.zip')"),
        cell_md("## After downloading\nCopy the zip contents back into `Machine_Learning/Models/Production/` and `Machine_Learning/Evaluation/Metrics/` on your laptop, then run `RUN_PREDICTION.bat`."),
    ], kernel_name="python3")
    write(NB_COLAB / "AgriPredict_Wheat_Forecast_Colab.ipynb", colab)


if __name__ == "__main__":
    main()
