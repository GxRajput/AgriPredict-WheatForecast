# Architecture and Diagrams (Mermaid)

These diagrams match the implemented project. Edit them in any Mermaid editor (VS Code Markdown Preview, mermaid.live, GitHub).

## 1. Complete system architecture

```mermaid
flowchart LR
    AMIS[AMIS Punjab official daily price page] -->|HTTP form per date| COLL[amis_collector.py]
    COLL -->|raw quotes + verified daily obs| DB[(SQLite Database)]
    COLL -->|CSV checkpoints| RAW[Data/Raw/.../amis_daily]
    DB --> PRE[preprocess.py]
    PRE --> PROC[Data/Processed/*.csv]
    PROC --> FEAT[build_features.py]
    FEAT --> TRAIN[train.py]
    TRAIN --> ART[Models/Production/*.joblib + active_model.json]
    ART --> INF[predict.py forecasting engine]
    DB --> INF
    FEAT --> INF
    INF --> API[FastAPI Prediction Service]
    API --> RN[React Native demo JS/JSX]
    AUT[daily_update.py] --> COLL
    AUT --> PRE
    AUT --> FEAT
    AUT --> INF
    AUT --> MON[monitor.py]
    MON --> DB
    AUT --> RET[conditional retrain / rollback]
    RET --> TRAIN
    EXP[explain.py] --> API
```

## 2. Data collection workflow

```mermaid
flowchart TD
    A[Start date range] --> B{Date already checked?}
    B -- yes --> A
    B -- no --> C[Load AMIS form VIEWSTATE]
    C --> D[POST date + Wheat checkbox]
    D --> E{Timeout or error?}
    E -- yes, retry max 3 --> C
    E -- no --> F{Parse Wheat row}
    F -- quote present --> G[Insert raw_quotes + daily_observations]
    F -- dash / missing --> H[Mark date checked has_data=0]
    G --> I[Write CSV checkpoint]
    H --> J[Commit every 2 dates]
    I --> J
    J --> A
```

## 3. Data preprocessing pipeline

```mermaid
flowchart LR
    R[raw_quotes] --> Q[Quality checks: range, min<=modal<=max, jump vs recent median]
    Q --> W[Flagged outliers excluded from modelling, kept in archive]
    Q --> V[Valid daily observations]
    V --> M[Monthly aggregation]
    V --> C[Calendar series with observed flag]
    C --> S[Chronological split train / validation / test with 45-day embargo]
```

## 4. Machine Learning pipeline

```mermaid
flowchart LR
    D[Feature dataset] --> Sp[Chronological split]
    Sp --> Tr[Train rows]
    Sp --> Va[Validation rows]
    Sp --> Te[Untouched test rows]
    Tr --> M1[Ridge grid]
    Tr --> M2[HistGradientBoosting grid]
    Tr --> M3[SARIMAX at rolling origins]
    Va --> Sel[Select lowest MAE per horizon]
    Sel --> Lock[Lock selection]
    Lock --> Refit[Refit on train+validation]
    Refit --> Eval[Evaluate once on test]
    Eval --> Prod[Production artifacts + model card]
```

## 5. Database ERD (simplified)

```mermaid
erDiagram
    MARKETS ||--o{ DAILY_OBSERVATIONS : has
    COMMODITIES ||--o{ DAILY_OBSERVATIONS : has
    SOURCES ||--o{ RAW_QUOTES : provides
    SOURCES ||--o{ DAILY_OBSERVATIONS : provides
    MARKETS ||--o{ RAW_QUOTES : reported_in
    COMMODITIES ||--o{ RAW_QUOTES : reported_in
    FORECAST_RUNS ||--o{ FORECAST_VALUES : contains
    FORECAST_VALUES ||--o| ACTUAL_VS_PREDICTED : evaluated_by
    MODEL_VERSIONS ||--o{ FORECAST_RUNS : generates
    DAILY_OBSERVATIONS ||--o{ HISTORICAL_CORRECTIONS : corrected
```

## 6. DFD Level 0 (context)

```mermaid
flowchart LR
    U[Farmer / Analyst / Android user] -->|request prices, forecasts| S[AgriPredict Wheat Forecast ML]
    S -->|latest price, 7-day and 30-day forecasts, explanation| U
    AMIS[AMIS Punjab] -->|official daily wholesale prices| S
    S -->|stored data + model state| DB[(Local SQLite)]
```

## 7. DFD Level 1

```mermaid
flowchart TD
    U[User / App] --> P1[1. Collect data]
    AMIS[AMIS Punjab] --> P1
    P1 --> D1[(raw_quotes / daily_observations)]
    D1 --> P2[2. Preprocess and validate]
    P2 --> D2[(processed datasets)]
    D2 --> P3[3. Engineer features]
    P3 --> D3[(feature dataset)]
    D3 --> P4[4. Train / validate / test models]
    P4 --> D4[(models + metrics)]
    D4 --> P5[5. Forecast 7 / 30 days]
    D1 --> P5
    P5 --> D5[(forecast_runs / forecast_values)]
    P5 --> U
    P1 --> P6[6. Monitor and update]
    P6 --> P2
```

## 8. DFD Level 2 (forecast process)

```mermaid
flowchart LR
    A[Latest verified observation] --> B[Build feature row]
    C[Production model 7] --> D[Day-7 price]
    E[Production model 30] --> F[Day-30 price]
    B --> C
    B --> E
    D --> G[30-day anchored path]
    F --> G
    G --> H[Intervals from validation residual sigma]
    H --> I[Forecast JSON + database rows]
```

## 9. Feature engineering

```mermaid
flowchart LR
    P[Daily price series] --> L[Calendar lags 1,2,3,7,14,21,30]
    P --> O[Observation lags 1,2,3]
    P --> R[Rolling mean/std/min/max 7,14,30]
    P --> M[Momentum and percent changes]
    D[Date] --> C[Calendar, Rabi sowing/harvest, quarter]
    Q[Arrivals] --> A[last quantity]
    P --> F[days since last observation]
    L --> X[Feature vector]
    O --> X
    R --> X
    M --> X
    C --> X
    A --> X
    F --> X
```

## 10-12. Training, validation and comparison

```mermaid
flowchart TD
    A[Train rows only] --> B[Fit imputer + scaler + model per horizon]
    B --> C[Predict validation rows]
    C --> D[MAE per candidate]
    D --> E[Hold-out test rows]
    E --> F[Final comparison table]
```

## 13-14. Seven-day and thirty-day forecasting

```mermaid
flowchart LR
    O[Latest verified date] --> F7[Direct day-7 model]
    O --> F30[Direct day-30 model]
    F7 --> G[Geometric anchored path]
    F30 --> G
    G --> D7[Days 1-7 path]
    G --> D30[Days 8-30 path]
```

## 15. Explainable AI

```mermaid
flowchart LR
    L[Latest feature row] --> R[Ridge: exact linear contributions]
    L --> T[HistGB: permutation importance x deviation]
    L --> S[SARIMAX: level, momentum, freshness]
    R --> X[English + Urdu explanation]
    T --> X
    S --> X
```

## 16-19. Daily update, continuous learning, retraining and rollback

```mermaid
flowchart TD
    A[Daily job] --> B[Collect last 7 days]
    B --> C[Preprocess + features]
    C --> D[Refresh forecasts]
    D --> E[Reconcile forecast vs actual]
    E --> F{Retrain trigger?}
    F -- no --> G[Keep champion]
    F -- yes --> H[Archive champion]
    H --> I[Train challenger]
    I --> J{Challenger validation MAE better?}
    J -- yes --> K[Promote challenger]
    J -- no --> L[Rollback to champion]
```

## 20. Prediction service

```mermaid
flowchart LR
    C[Client] -->|GET /api/v1/forecast/7| F[FastAPI app]
    C -->|GET /health| F
    F --> E[Forecasting engine]
    E --> D[(SQLite)]
    E --> M[Production models]
    A[Admin with X-Admin-Token] -->|POST collect/retrain/validate/rollback| F
```

## 21. React Native integration

```mermaid
flowchart LR
    RN[React Native JS/JSX demo] -->|HTTP JSON| API[FastAPI on laptop]
    API --> ML[Python forecasting engine]
```

## 22. Deployment architecture

```mermaid
flowchart LR
    L[Local laptop: API + scheduler] --> DB[(SQLite)]
    T[Windows Task Scheduler] -->|daily_update.py| L
    C[Optional cloud VM / Colab] -.->|training only| M[Model artifacts]
```

## 23. Git workflow

```mermaid
flowchart LR
    W[Working files] --> S[git add selected files]
    S --> C[git commit checkpoint per phase]
    C --> H[Local history only; no remote push]
```
