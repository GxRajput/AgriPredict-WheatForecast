# 16. Backup, Restore and Security Review

## Backup

- Database: `Database/Backups/agripredict_wheat_<timestamp>.db` created with SQLite's backup API.
  Command:
  ```
  .venv\Scripts\python.exe -c "from Shared import db; print(db.backup_database())"
  ```
- Models: keep a copy of `Machine_Learning/Models/Production/` (small, a few hundred KB).
- Data files: `Machine_Learning/Data/Processed/`, `Training/`, `Validation/`, `Testing/`,
  `Metadata/` can be rebuilt from the database, but copying them is faster.
- Reports: `Reports/` and `Documentation/` are small; include them in any backup.
- A backup manifest (`Releases/BACKUP_MANIFEST.txt`) lists what to copy and the SHA-256 hashes.

## Restore

1. Stop the API and any running pipeline.
2. Validate the backup file opens and has the expected tables.
3. Copy the backup to `Database/agripredict_wheat.db` (keep the old file as `.bak`).
4. Run `RUN_ALL_TESTS.bat` and `RUN_PREDICTION.bat` to confirm.

`Shared/db.py` provides `restore_database(path)` which checks the file before replacing.

## Secrets

- No API key, token or password is in the source code, logs or reports.
- `.env` is ignored by Git. `.env.example` shows the names only.
- The PakDataHub importer refuses to run without a key.
- Admin endpoints are disabled until a token is set (verified: 503 `ADMIN_NOT_CONFIGURED`).

## Application security

| Risk | Control |
|---|---|
| SQL injection | Parameterised queries only |
| Path traversal | Fixed project paths from `Shared/config.py`; no user-supplied file paths |
| Untrusted model files | Only local artifacts produced by this project are loaded |
| Huge downloads | Request timeouts and size limits in the collector |
| Open API | Binds to 127.0.0.1; CORS restricted; admin requires token |
| Log leakage | Logs record counts and errors, not credentials or full HTML |
| Duplicate data | Unique indexes and upserts |
| Fake data | Quality rules and origin checks; no synthetic prices in training |
| Dependency risk | Pinned versions; no untrusted install scripts; TLS never disabled |

## Data privacy

The project uses public official market prices only. No personal or farm data is stored.

## Remaining security limitations

- The service uses HTTP locally. If exposed on a LAN, use HTTPS and a reverse proxy.
- Admin token comparison is simple equality; use a long random value.
- No rate limiting on the API (local use only).
- Pickle-based joblib artifacts must never be loaded from an untrusted source.
- Backups are unencrypted; store them on a protected drive.
