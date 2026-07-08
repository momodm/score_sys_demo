# Database Scripts

`scoring_system_pgsql.sql` is the versioned PostgreSQL 9.2.4 demo schema for the local scoring backend.

Source file:

```text
D:\专家评分系统\2026_07_08_现场活动评分系统需求文档 v3\scoring_system_pgsql.sql
```

Usage:

```powershell
cd D:\专家评分系统\backend
.\scripts\recreate_demo_db.ps1
```

Safety notes:

- The script is for the local demo database `score_sys_demo`.
- Do not execute it against MySQL `GreatArtEx`.
- Do not execute it against the remote PostgreSQL `score_sys`.
- Formal production schema changes must be recorded separately with migration and rollback SQL.
