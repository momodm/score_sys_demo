# Changelog

## 2026-07-08 - v3 demo database sync

Commit: `c796572 Sync v3 demo database SQL`

### Changed

- Added the v3 PostgreSQL demo schema into the backend repository at `database/scoring_system_pgsql.sql`.
- Added `database/README.md` to explain the demo database script scope and safety notes.
- Updated `scripts/recreate_demo_db.ps1` so the local demo database rebuild uses the versioned SQL in this repository by default.
- Improved the rebuild script error message when local PostgreSQL is not running.
- Updated `README.md` to document the v3 SQL source and local demo database rebuild flow.

### Validation

- Rebuilt local PostgreSQL demo database `score_sys_demo`.
- Verified the demo database has 8 public tables.
- Verified local `score_sys` was not populated with `scoring_%` demo tables.
- Ran `python manage.py check`.
- Ran `python manage.py smoke_check`.
- Verified `/api/docs` and `/api/openapi.json` returned HTTP 200.

### Safety Notes

- MySQL `GreatArtEx` was not modified.
- Remote PostgreSQL `score_sys` was not modified.
- `.env`, `.venv`, `logs`, caches, and database data are not committed.
