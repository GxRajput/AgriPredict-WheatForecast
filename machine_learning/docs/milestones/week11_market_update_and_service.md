# Weeks 10-11: Market update and prediction service

Proposal task 7 (integration member and ML member) - ML part. Date: 30 Dec 2026.

## Delivered

- AgriBazaar Layyah collector: adds new wheat quotes that AMIS has not published
  (17 to 29 Dec 2026). Latest saved quote: 29 Dec 2026, PKR 6,280 per 40 kg.
- Daily update script: collects AMIS and AgriBazaar quotes, saves new rows in SQLite, detects
  new prices, retrains the models, refreshes the 7-day and 30-day forecasts, and updates
  monitoring. A background scheduler runs it daily when `AGRIPREDICT_AUTO_UPDATE=1`.
- FastAPI prediction service with dashboard at `/`: current price card, forecast tables,
  history chart, top 3 models, full comparison table and key factors. API docs page and
  explanation tab removed as requested by the team.
- Forecast dates always move forward from today (Asia/Karachi): 7 days to 6 Jan 2027 and
  30 days to 29 Jan 2027.
- Deployment files: Dockerfile, Render blueprint and deployment guide.
- Pytest suite: 33 tests pass.

## Not in this module (other owners or later weeks)

- Weather service and buyer search (integration member, Task 7).
- Android frontend modules, team backend and farm database (other members).
- Final report, presentation and defence material (Task 10, weeks 15-16).
