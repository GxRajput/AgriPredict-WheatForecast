# Proposal timeline and repository milestones

Source: *AgriPredict: Crop Price Forecasting and Farm ERP*, Final Year Project Proposal,
submitted 19-10-2026. The proposal gives a 16-week plan. Week 1 starts Monday 19 October 2026.

## 16-week plan (proposal Table 4)

| Week | Dates (2026-2027) | ID | Task | Responsible | Repository milestone |
|---|---|---|---|---|---|
| 1-2 | 19 Oct - 01 Nov | 1 | Requirements and proposal refinement | All members | `v0.1.0-week02-project-setup` (21 Oct 2026) |
| 2-4 | 26 Oct - 15 Nov | 2 | Literature review and data source feasibility | All members | `v0.2.0-week04-data-feasibility` (04 Nov 2026) |
| 4-6 | 09 Nov - 22 Nov | 3 | System design, database and interface prototype | Android and database members | Not in ML module |
| 4-7 | 09 Nov - 06 Dec | 4 | Historical data collection and cleaning | ML and data member | `v0.3.0-week07-data-pipeline` (25 Nov 2026) |
| 7-10 | 30 Nov - 27 Dec | 5 | Baseline and candidate model development | ML and data member | `v0.4.0-week10-models` (14 Dec 2026) |
| 7-11 | 30 Nov - 03 Jan | 6 | Android core modules and farm finance | Android development member | Not in ML module |
| 10-12 | 21 Dec - 10 Jan | 7 | Weather, market and buyer search integration | Integration member and ML member | Market data and daily update started: `v1.0.0-week11-ml-service` (30 Dec 2026) |
| 12-14 | 04 Jan - 24 Jan | 8 | Reports, Urdu interface and module integration | All members | Planned: `v1.1.0-week14-integration` |
| 14-15 | 18 Jan - 31 Jan | 9 | System, usability and model testing | All members | Planned: `v1.2.0-week15-testing` |
| 15-16 | 25 Jan - 07 Feb | 10 | Final report, presentation and defence preparation | All members | Planned: `v2.0.0-week16-final` |

Today (30 Dec 2026) is Week 11 of the plan. ML module work is on schedule: data collection,
cleaning, model comparison and the prediction service are done. Weather and buyer search are
outside the ML module and are still with the integration member.

## ML module tasks by week (proposal section 6.5 and Table 4)

| Weeks | ML work from proposal | Status | Evidence in `machine_learning/` |
|---|---|---|---|
| 2-4 | Literature review, check data sources and labels | Done | `docs/milestones/week04_literature_and_sources.md` |
| 4-7 | Collect historical Layyah wheat prices, clean data, check missing values and outliers | Done | `Data_Collection/`, `Preprocessing/`, `Database/`, `Reports/Data/` |
| 7-10 | Build seasonal naive baseline, XGBoost regressor and Chronos candidates; compare on a chronological test set with MAE and RMSE | Done (23 models tested; Gradient Boosting won both horizons) | `Shared/modeling.py`, `Training/train.py`, `Evaluation/` |
| 10-12 | Connect market prices and daily model learning to the app | In progress: market collection, daily retrain and forecast API done | `Automation/`, `Prediction_Service/` |
| 12-14 | Reports and module integration | Planned | `FINAL_PROJECT_REPORT.md`, API ready for app |
| 14-15 | Model testing and usability checks | Tests done (33 pytest tests pass) | `Tests/`, `Reports/Testing/` |
| 15-16 | Final report, presentation and demo video | Demo video prepared 30 Dec 2026 | `README.md`, screenshots |

## Note on model plan vs. final implementation

The proposal named Amazon Chronos-T5-Small as the main candidate and XGBoost plus a seasonal
naive baseline as comparisons. During development the candidate list was widened to 23 models
(linear, tree, boosting, kernel, neighbours and probabilistic families plus two baselines).
Chronos fine-tuning and XGBoost installs were skipped because the training laptop could not
download them and the sparse Layyah history is too small for fine-tuning a large pretrained
model. This change and its reason are recorded in `machine_learning/README.md`.
