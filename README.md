# 现场活动评分系统后端

本目录为评分系统演示阶段后端工程，使用 `Python 3.10 + Django 3.2.24 + django-ninja 1.3.0`。

## 数据库

- 本地演示库：`score_sys_demo`
- PostgreSQL：`9.2.4`
- 初始化脚本：`database/scoring_system_pgsql.sql`
- SQL 来源：`D:\专家评分系统\2026_07_08_现场活动评分系统需求文档 v3\scoring_system_pgsql.sql`
- 原报名库 `GreatArtEx`：只读数据源，本工程不会写入或修改。

数据库改动强制走脚本或 Django 管理命令，禁止用临时 `manage.py shell`、Navicat 手工编辑、未记录 SQL 直接改库。每次数据库结构或数据变化都要同步补充 `开发手册/数据库变更记录`。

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

如需创建或更新本地演示登录账号，先 dry-run，再执行：

```powershell
cd D:\专家评分系统\backend
.\.venv\Scripts\python.exe manage.py ensure_demo_accounts --dry-run
.\.venv\Scripts\python.exe manage.py ensure_demo_accounts
```

## 启动

```powershell
cd D:\专家评分系统\backend
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

接口文档地址：

- `http://127.0.0.1:8000/api/docs`
- OpenAPI JSON：`http://127.0.0.1:8000/api/openapi.json`

## 一键启动

双击后端仓库根目录的 `start_dev.cmd`，会自动检查并启动：

- 本地 PostgreSQL 9.2.4，端口 `5432`
- Django 后端，端口 `8000`
- Vue 前端，端口 `5173`

也可以用 PowerShell 启动：

```powershell
cd D:\专家评分系统\backend
.\scripts\start_dev.ps1 -OpenBrowser
```

启动成功后访问：

- 前端：`http://127.0.0.1:5173/`
- 后端接口文档：`http://127.0.0.1:8000/api/docs`

运行日志会写入 `backend/logs`，该目录不会进入 Git。

如果 `8000` 或 `5173` 已被其他项目占用，启动脚本会提示占用进程并停止启动。关闭占用程序后重新运行，或按端口停止：

```powershell
cd D:\专家评分系统\backend
.\scripts\stop_dev.ps1 -Ports 5173
```

关闭本地前后端：

```powershell
cd D:\专家评分系统\backend
.\scripts\stop_dev.ps1
```

## 前端演示

本仓库的 `frontend/xinpingfen` 目录为前端演示代码，来源于 `HE343483/goden_score.git`，已配置本地开发接口地址：

```env
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

本地启动：

```powershell
cd D:\专家评分系统\backend\frontend\xinpingfen
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

前端地址：`http://127.0.0.1:5173/`

当前前端页面仍主要使用本地 mock/localStorage 数据，后续真正联调时需要把页面 store 接入 `src/api` 中已准备的接口封装。

## 模板 Excel 导出

保留原有简表导出接口，同时新增三类按模板格式导出的 Excel：

```text
GET /api/admin/exports/scoreTable?title=艺术表演类集体项目-班级合唱-甲组
GET /api/admin/exports/expertSummary?title=艺术表演类集体项目-班级合唱-甲组
GET /api/admin/exports/publicTable?title=艺术表演类集体项目-班级合唱-甲组
```

可选筛选参数：`majorCategory`、`subCategory`、`detailCategory`、`group`、`status`、`keyword`。

模板导出的标题规则：

- 第一行固定为 `四川省第十一届大学生 艺术展演活动`。
- 第二行使用 `title` 参数；未传时按节目大类、子类、细分、组别自动拼接。
- 第三行分别为 `成绩表`、`专家汇总表`、`公示表`。
- 文件名分别为 `{title}成绩表.xlsx`、`{title}专家汇总表.xlsx`、`{title}公示表.xlsx`。

模板文件存放在 `scoring/templates/excel`，导出时会保留模板的合并单元格、字体、列宽、行高、边框和页面方向。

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
