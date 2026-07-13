# Changelog

## 2026-07-13 - Apifox API document

Commit: pending

### Changed

- Added `docs/API接口汇总-Apifox测试.md` with current backend API paths, auth headers, request bodies, response examples, status enums, export types, and recommended Apifox test order.
- Updated the Apifox document to use `/api/...` paths directly because Apifox already has `http://127.0.0.1:8000` configured as the environment prefix URL.

### Validation

- Cross-checked routes against `scoring/api.py`.
- Cross-checked export type aliases against `scoring/exports.py`.
- Verified the document no longer uses the old custom base URL variable.

### Safety Notes

- Documentation-only change.
- No code or database changes were made.

## 2026-07-13 - frontend backend integration

Commit: pending

### Changed

- Replaced frontend mock login with backend `POST /api/auth/login`, storing tokens and user info in `localStorage`.
- Replaced mock score data with backend expert/admin program APIs.
- Wired expert score save and submit actions to `/api/expert/scores/save` and `/api/expert/scores/submit`.
- Wired admin program loading and abandoned/restore actions to `/api/admin/programs`.
- Replaced frontend CSV export with backend Excel download via `/api/admin/exports/scoreTable`.
- Added API helper functions for envelope unwrapping and Excel filename handling.
- Extended backend export filtering to support comma-separated `keywords` across code, name, and category fields.
- Added role-based route guards so experts stay on scoring pages and administrators stay on export pages.

### Validation

- Ran `python manage.py check`.
- Ran `python manage.py smoke_check` after starting local PostgreSQL.
- Ran frontend `npm run type-check`.
- Ran frontend `npm run build`.
- Verified browser login flow: `expert01` opened `/scoring` with 3 rows; `admin` opened `/export` with 5 rows.

### Safety Notes

- No database schema changes were made.
- No database data import or manual database edit was performed.
- The first smoke-check attempt failed because local PostgreSQL was not running; after starting PostgreSQL, smoke checks passed.

## 2026-07-12 - database scripted-change policy

Commit: pending

### Changed

- Added a mandatory policy that every database change must be performed by a versioned script or Django management command.
- Added `ensure_demo_accounts` so demo account creation/update can be run as a repeatable command instead of temporary shell code.
- Updated `README.md` with the scripted database-change rule and demo account command.
- Added a database change policy document under the development manual.

### Validation

- Ran `python manage.py check`.
- Ran `python manage.py ensure_demo_accounts --dry-run`; it reported 0 creates and 3 updates without modifying the database.

### Safety Notes

- No database write is performed by this policy update.
- `ensure_demo_accounts` refuses to run unless the configured database name is `score_sys_demo`.

## 2026-07-12 - frontend API field alignment

Commit: pending

### Changed

- Login now accepts frontend page fields `username/password` and keeps `account/password` compatibility.
- User responses now include `username`; `role` is returned as frontend role `expert/exporter`, with `roleCode` preserving `EXPERT/ADMIN`.
- Program, assignment, score, and exemption responses now include frontend `school` and numeric `status` fields while keeping `schoolName`, `programStatus`, and `scoreStatus`.
- Expert create/update accepts `username` and `school` aliases.
- Added admin aliases for `POST /api/admin/experts` and `PATCH /api/admin/experts/{id}` to match the frontend endpoint file.
- Updated frontend API definitions so login params prefer `username` and expert score save is listed as `SCORES_SAVE`.
- Added an interface alignment document and a database data-change record for today's demo data edits.

### Validation

- Ran `python manage.py check`.
- Ran `python manage.py smoke_check`.
- Verified login accepts both `username/password` and `account/password`.
- Verified `POST /api/admin/experts` accepts `username/school/status`.
- Verified `PATCH /api/admin/experts/{id}` accepts `school/status`.
- Cleaned up the temporary `field_test_expert` record created during alias endpoint checks.
- Ran frontend `npm run type-check`.

### Safety Notes

- No database schema changes are made by this interface alignment.
- Existing backend fields are retained as compatibility aliases.

## 2026-07-12 - sanitized demo person import

Commit: pending

### Changed

- Added `import_demo_person_csv` for importing sanitized CSV person data into the local demo database.
- The command reads GB18030 CSV files, upserts schools by name, and upserts persons by source `id`.
- Sensitive `card` and `phone` values are always imported as `NULL`.
- The `person.id` sequence is reset after explicit-id imports to avoid future primary-key conflicts.

### Validation

- Ran `python manage.py check`.
- Dry-run import from `D:\person - 副本.csv` found 301 importable rows and 1 skipped blank row.
- Imported 301 sanitized persons into local `score_sys_demo`; `school` count is 23.
- Verified `card` and `phone` are NULL for all imported persons.
- Re-ran dry-run after import; it reported 0 creates and 301 updates.
- Ran `python manage.py smoke_check`.

### Safety Notes

- The command is intended for local `score_sys_demo` demo data only.
- No database schema changes are made.
- MySQL `GreatArtEx` and remote PostgreSQL `score_sys` are not modified.

## 2026-07-10 - local one-click launcher

Commit: pending

### Changed

- Added `start_dev.cmd` as a double-click entry for local development startup.
- Added `scripts/start_dev.ps1` to start local PostgreSQL, Django backend, and Vue frontend with port checks and log files.
- Added ownership checks for ports `8000` and `5173` so another local project cannot be mistaken for this scoring system.
- Added `scripts/stop_dev.ps1` to stop the local backend and frontend dev ports.
- Updated `README.md` with one-click startup, URLs, logs, port conflict handling, and stop instructions.

### Validation

- PowerShell syntax checked for the new launcher scripts.
- Ran `scripts/start_dev.ps1 -SkipInstall`; PostgreSQL, backend `8000`, and frontend `5173` were listening afterward.
- Verified `http://127.0.0.1:8000/api/docs` and `http://127.0.0.1:5173/` returned HTTP 200.
- Confirmed a stale Vite process from another project on port `5173` is now reported as a conflict instead of being treated as the scoring frontend.
- Existing runtime logs, virtual environments, frontend dependencies, and build outputs remain ignored.

### Safety Notes

- No database schema changes were made.
- MySQL `GreatArtEx` and remote PostgreSQL `score_sys` were not modified.
- The launcher starts local processes only and writes logs under `backend/logs`.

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
