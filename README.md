# 现场活动评分系统后端

本目录为评分系统演示阶段后端工程，使用 `Python 3.10 + Django 3.2.24 + django-ninja 1.3.0`。

## 数据库

- 本地演示库：`score_sys_demo`
- PostgreSQL：`9.2.4`
- 初始化脚本：`database/scoring_system_pgsql.sql`
- SQL 来源：`D:\专家评分系统\2026_07_08_现场活动评分系统需求文档 v3\scoring_system_pgsql.sql`
- 原报名库 `GreatArtEx`：只读数据源，本工程不会写入或修改。

## 初始化

```powershell
cd D:\专家评分系统\backend
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

如需重建本地演示库：

```powershell
cd D:\专家评分系统\backend
.\scripts\recreate_demo_db.ps1
```

重建脚本只允许处理本地 `score_sys_demo`，不会修改远程 `score_sys` 或 MySQL `GreatArtEx`。

如数据库表已存在，只重新写入演示数据：

```powershell
cd D:\专家评分系统\backend
.\.venv\Scripts\python.exe manage.py seed_demo_data
```

## 启动

```powershell
cd D:\专家评分系统\backend
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

接口文档地址：

- `http://127.0.0.1:8000/api/docs`
- OpenAPI JSON：`http://127.0.0.1:8000/api/openapi.json`

## 演示账号

| 角色 | 账号 | 密码 |
|---|---|---|
| 管理员 | `admin` | `Admin@123` |
| 专家 | `expert01` | `Expert@123` |
| 专家 | `expert02` | `Expert@123` |

## 验证

```powershell
cd D:\专家评分系统\backend
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py smoke_check
```
