# Changelog

## 2026-07-09 - template Excel exports

Commit: `Add template Excel exports`

### Changed

- Added three template-based Excel export types: `scoreTable`, `expertSummary`, and `publicTable`.
- Added the provided Excel templates under `scoring/templates/excel` so exports preserve the source files' merged cells, fonts, row heights, column widths, borders, and page setup.
- Updated export filenames to use `{title}成绩表.xlsx`, `{title}专家汇总表.xlsx`, and `{title}公示表.xlsx` with UTF-8 `Content-Disposition` headers.
- Kept existing simple exports such as `summary`, `programs`, `experts`, `assignments`, `unscored`, `noScore`, and `progress` available.
- Added smoke-check coverage for the three template export endpoints.

### Validation

- Ran `python manage.py check`.
- Started local PostgreSQL 9.2.4 for export verification.
- Verified `/api/admin/exports/scoreTable`, `/api/admin/exports/expertSummary`, and `/api/admin/exports/publicTable` return valid `.xlsx` content.
- Verified title rows, Chinese filenames, merged ranges, column widths, row heights, title fonts, and table borders against the templates.

### Safety Notes

- No database schema changes were made.
- MySQL `GreatArtEx` and remote PostgreSQL `score_sys` were not modified.
- The user-provided source Excel files were read and copied into the backend repository as templates; the original files were not modified.

## 2026-07-08 - frontend demo integration

Commit: `Add frontend demo integration`

### Changed

- Added the Vue 3 frontend demo source under `frontend/xinpingfen`.
- Added `frontend/xinpingfen/.env.development` with the local demo API base URL `http://127.0.0.1:8000/api`.
- Kept backend code at the repository root and frontend code under `frontend/` so the personal demo repository can carry both sides for handoff and local demonstrations.
- Excluded frontend `.git`, `node_modules`, build output, test reports, and runtime logs from the copied demo repository content.
- Fixed frontend type/build blockers found during push validation: added the `/auth/me` endpoint constant, normalized nullable judge scores, guarded empty export groups, and replaced a non-existent Element Plus `Submit` icon with `Select`.

### Validation

- Ran `npm install` in `D:\专家评分系统\frontend\xinpingfen`.
- Started the frontend locally at `http://127.0.0.1:5173/`.
- Verified the frontend returned HTTP 200 and displayed the login page in the in-app browser.
- Confirmed only the frontend dev server was listening on port `5173`; backend port `8000` was not running during the frontend-only check.
- Ran `python manage.py check`.
- Ran `npm install` and `npm run build` in `backend/frontend/xinpingfen`; build passed with non-blocking Rolldown annotation and large chunk warnings from dependencies/bundle size.

### Safety Notes

- The original frontend repository `HE343483/goden_score.git` was used only as a source and was not pushed to.
- The shared backend repository `happy-code-egg/score_Backend.git` was not pushed to.
- MySQL `GreatArtEx` and remote PostgreSQL `score_sys` were not modified.
- `node_modules`, logs, virtual environments, and local backend `.env` files are not committed.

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
