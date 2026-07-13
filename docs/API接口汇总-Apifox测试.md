# 现场活动评分系统 API 接口汇总（Apifox 测试用）

更新时间：2026-07-13\
后端地址：`http://127.0.0.1:8000`\
API 前缀：`/api`\
接口来源：`backend/scoring/api.py`

## 1. Apifox 环境配置

Apifox 中已经配置“开发环境”的前置 URL：

```text
http://127.0.0.1:8000
```

因此本文档中的接口地址都直接使用 `/api/...` 相对路径，不再使用自定义地址变量。

建议在 Apifox 中只维护 token 环境变量：

| 变量名           | 示例值                         | 说明          |
| ------------- | --------------------------- | ----------- |
| `adminToken`  | 登录后复制 `data.accessToken`    | 管理员 token   |
| `expertToken` | 登录后复制 `data.accessToken`    | 专家 token    |

除登录接口外，其他接口统一添加请求头：

```http
Authorization: Bearer {{adminToken}}
```

或专家接口使用：

```http
Authorization: Bearer {{expertToken}}
```

## 2. 测试账号

| 角色  | 账号         | 密码           | 说明      |
| --- | ---------- | ------------ | ------- |
| 管理员 | `admin`    | `Admin@123`  | 管理端、导出端 |
| 专家  | `expert01` | `Expert@123` | 专家评分端   |
| 专家  | `expert02` | `Expert@123` | 专家评分端   |

## 3. 通用响应格式

普通 JSON 接口统一返回：

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

异常响应示例：

```json
{
  "code": "VALIDATION_ERROR",
  "message": "错误说明",
  "errors": null
}
```

导出接口返回 Excel 文件流，不使用上述 JSON 包装。

## 4. 状态枚举

### 4.1 用户角色

| 字段         | 值          | 说明       |
| ---------- | ---------- | -------- |
| `role`     | `expert`   | 专家       |
| `role`     | `exporter` | 管理员/导出人员 |
| `roleCode` | `EXPERT`   | 专家原始角色   |
| `roleCode` | `ADMIN`    | 管理员原始角色  |

### 4.2 前端节目/评分状态

| `status` | 说明       |
| -------: | -------- |
|      `0` | 未评分 / 正常 |
|      `1` | 草稿已保存    |
|      `2` | 已提交      |
|     `-1` | 无需评分     |
|     `-2` | 弃赛       |
|     `-3` | 同校回避     |

### 4.3 后端评分状态

| `scoreStatus` | 说明   |
| ------------- | ---- |
| `UNSCORED`    | 未评分  |
| `DRAFT`       | 草稿   |
| `SUBMITTED`   | 已提交  |
| `NO_SCORE`    | 无需评分 |

### 4.4 无需评分原因

| `noScoreReason`        | 说明   |
| ---------------------- | ---- |
| `ABANDONED`            | 弃赛   |
| `SAME_SCHOOL_CONFLICT` | 同校回避 |

## 5. 认证接口

### 5.1 登录

`POST /api/auth/login`

权限：无

请求体：

```json
{
  "username": "admin",
  "password": "Admin@123"
}
```

兼容字段：`username` 可替换为 `account`。

响应 `data`：

```json
{
  "accessToken": "jwt-token",
  "refreshToken": "jwt-token",
  "tokenType": "Bearer",
  "expiresIn": 86400,
  "user": {
    "id": 1,
    "name": "评分管理员",
    "account": "admin",
    "username": "admin",
    "role": "exporter",
    "roleCode": "ADMIN"
  }
}
```

### 5.2 当前用户

`GET /api/auth/me`

权限：登录用户

请求头：

```http
Authorization: Bearer {{adminToken}}
```

响应 `data`：

```json
{
  "user": {
    "id": 1,
    "name": "评分管理员",
    "account": "admin",
    "username": "admin",
    "role": "exporter",
    "roleCode": "ADMIN"
  }
}
```

### 5.3 退出登录

`POST /api/auth/logout`

权限：登录用户

响应 `data`：

```json
{
  "loggedOutAt": "2026-07-13 10:00:00"
}
```

## 6. 专家端接口

### 6.1 查看专家分配节目

`GET /api/expert/programs`

权限：专家

查询参数：

| 参数       | 类型     | 必填 | 说明                                                 |
| -------- | ------ | -- | -------------------------------------------------- |
| `status` | string | 否  | 后端状态筛选，如 `UNSCORED`、`DRAFT`、`SUBMITTED`、`NO_SCORE` |

响应 `data`：

```json
{
  "list": [
    {
      "id": 1,
      "code": "SCDYZ26B01XA0001",
      "hardCode": "B01",
      "name": "节目名称",
      "majorCategory": "艺术表演类集体项目",
      "subCategory": "班级合唱",
      "detailCategory": "",
      "teamType": "集体",
      "group": "甲组",
      "school": "示例学校",
      "schoolName": "示例学校",
      "orderNo": 1,
      "assignmentId": 1,
      "status": 0,
      "programStatus": "NORMAL",
      "score": null,
      "scoreStatus": "UNSCORED",
      "noScoreReason": null,
      "comment": null,
      "submittedAt": null
    }
  ]
}
```

### 6.2 保存草稿分

`POST /api/expert/scores/save`

权限：专家

请求体：

```json
{
  "items": [
    {
      "programId": 3,
      "score": 88.5,
      "comment": "可选评语"
    }
  ]
}
```

字段规则：

| 字段                  | 类型     | 必填 | 说明           |
| ------------------- | ------ | -- | ------------ |
| `items[].programId` | number | 是  | 节目 ID，不是节目编码 |
| `items[].score`     | number | 是  | 0-100，最多两位小数 |
| `items[].comment`   | string | 否  | 评语           |

响应 `data`：

```json
{
  "savedIds": [1],
  "submitted": false
}
```

### 6.3 提交分数

`POST /api/expert/scores/submit`

权限：专家

请求体：

```json
{
  "items": [
    {
      "programId": 3,
      "score": 88.5,
      "comment": "可选评语"
    }
  ]
}
```

说明：

- 传 `items` 时：保存并提交指定节目。
- 传空数组或不传 `items` 时：提交该专家已有草稿分。
- 若配置不允许提交后修改，已提交分数不能再次修改。

响应 `data`：

```json
{
  "savedIds": [1],
  "submitted": true
}
```

### 6.4 查看专家已评分记录

`GET /api/expert/records`

权限：专家

响应 `data`：

```json
{
  "list": [
    {
      "id": 1,
      "code": "SCDYZ26B01XA0001",
      "name": "节目名称",
      "score": "95.25",
      "status": 2,
      "scoreStatus": "SUBMITTED",
      "submittedAt": "2026-07-13 10:00:00"
    }
  ]
}
```

## 7. 管理端节目接口

### 7.1 节目列表

推荐路径：

`GET /api/admin/programs`

兼容路径：

`GET /api/programs`

权限：管理员

查询参数：

| 参数              | 类型            | 必填 | 默认值  | 说明           |
| --------------- | ------------- | -- | ---- | ------------ |
| `keyword`       | string        | 否  | -    | 按编码、名称等关键字筛选 |
| `majorCategory` | string        | 否  | -    | 大类           |
| `subCategory`   | string        | 否  | -    | 子类           |
| `group`         | string        | 否  | -    | 组别           |
| `status`        | string/number | 否  | -    | 状态，`-2` 表示弃赛 |
| `page`          | number        | 否  | `1`  | 页码           |
| `pageSize`      | number        | 否  | `20` | 每页数量，最大 200  |

响应 `data`：

```json
{
  "list": [
    {
      "id": 1,
      "code": "SCDYZ26B01XA0001",
      "hardCode": "B01",
      "name": "节目名称",
      "majorCategory": "艺术表演类集体项目",
      "subCategory": "班级合唱",
      "detailCategory": "",
      "teamType": "集体",
      "group": "甲组",
      "school": "示例学校",
      "schoolName": "示例学校",
      "orderNo": 1,
      "status": 0,
      "programStatus": "NORMAL",
      "averageScore": "91.88",
      "score": "91.88",
      "rank": 1,
      "award": null,
      "participantCount": 0,
      "judges": []
    }
  ],
  "page": 1,
  "pageSize": 20,
  "total": 5
}
```

### 7.2 修改节目状态 / 弃赛恢复

推荐路径：

`PATCH /api/admin/programs/{programId}`

兼容路径：

`PATCH /api/programs/{programId}`

权限：管理员

请求体：

```json
{
  "status": -2
}
```

恢复正常：

```json
{
  "status": 0
}
```

可选更新学校名：

```json
{
  "status": 0,
  "school": "新的学校名称"
}
```

兼容字段：`school`、`schoolName`。

响应 `data`：返回更新后的节目对象。

## 8. 管理端专家接口

### 8.1 专家列表

推荐路径：

`GET /api/admin/experts`

兼容路径：

`GET /api/experts`

权限：管理员

查询参数：

| 参数         | 类型     | 必填 | 默认值  | 说明   |
| ---------- | ------ | -- | ---- | ---- |
| `page`     | number | 否  | `1`  | 页码   |
| `pageSize` | number | 否  | `20` | 每页数量 |

响应 `data`：

```json
{
  "list": [
    {
      "id": 2,
      "name": "专家一",
      "account": "expert01",
      "username": "expert01",
      "role": "expert",
      "roleCode": "EXPERT",
      "school": "示例学校",
      "schoolName": "示例学校",
      "title": "教授",
      "status": 1,
      "statusText": "ENABLED",
      "lastLoginAt": "2026-07-13 10:00:00",
      "assignedCount": 3,
      "requiredScoreCount": 2,
      "scoredCount": 1,
      "unscoredCount": 1,
      "noScoreCount": 1,
      "completionRate": "50.00"
    }
  ],
  "page": 1,
  "pageSize": 20,
  "total": 3
}
```

### 8.2 新增专家

推荐路径：

`POST /api/admin/experts`

兼容路径：

`POST /api/experts`

权限：管理员

请求体：

```json
{
  "name": "测试专家",
  "username": "expert_test",
  "password": "Expert@123",
  "school": "测试学校",
  "title": "教授",
  "status": 1
}
```

兼容字段：

- `username` 可替换为 `account`
- `school` 可替换为 `schoolName`
- `status` 支持 `1`、`0`、`enabled`、`disabled`

响应 `data`：返回新增专家对象。

### 8.3 修改专家

推荐路径：

`PATCH /api/admin/experts/{expertId}`

兼容路径：

`PATCH /api/experts/{expertId}`

权限：管理员

请求体：

```json
{
  "name": "测试专家改名",
  "school": "新学校",
  "title": "副教授",
  "status": 1
}
```

响应 `data`：返回更新后的专家对象。

## 9. 管理端分配接口

### 9.1 分配列表

推荐路径：

`GET /api/admin/assignments`

兼容路径：

`GET /api/assignments`

权限：管理员

查询参数：

| 参数         | 类型     | 必填 | 说明    |
| ---------- | ------ | -- | ----- |
| `expertId` | number | 否  | 按专家筛选 |

响应 `data`：

```json
{
  "list": [
    {
      "id": 1,
      "expertId": 2,
      "expertName": "专家一",
      "programId": 1,
      "programCode": "SCDYZ26B01XA0001",
      "programName": "节目名称",
      "school": "示例学校",
      "schoolName": "示例学校",
      "assignMode": "MANUAL",
      "assignValue": "",
      "createdAt": "2026-07-13 10:00:00"
    }
  ]
}
```

## 10. 管理端评分接口

### 10.1 评分明细

`GET /api/admin/scores`

权限：管理员

查询参数：

| 参数          | 类型     | 必填 | 默认值  | 说明                                        |
| ----------- | ------ | -- | ---- | ----------------------------------------- |
| `expertId`  | number | 否  | -    | 按专家筛选                                     |
| `programId` | number | 否  | -    | 按节目筛选                                     |
| `status`    | string | 否  | -    | `UNSCORED`、`DRAFT`、`SUBMITTED`、`NO_SCORE` |
| `page`      | number | 否  | `1`  | 页码                                        |
| `pageSize`  | number | 否  | `20` | 每页数量                                      |

响应 `data`：

```json
{
  "list": [
    {
      "expertId": 2,
      "expertName": "专家一",
      "programId": 1,
      "programCode": "SCDYZ26B01XA0001",
      "programName": "节目名称",
      "majorCategory": "艺术表演类集体项目",
      "group": "甲组",
      "school": "示例学校",
      "schoolName": "示例学校",
      "score": "95.25",
      "status": 2,
      "scoreStatus": "SUBMITTED",
      "noScoreReason": null,
      "comment": null,
      "submittedAt": "2026-07-13 10:00:00"
    }
  ],
  "page": 1,
  "pageSize": 20,
  "total": 1
}
```

### 10.2 管理端统计看板

`GET /api/admin/dashboard`

权限：管理员

响应 `data`：

```json
{
  "programTotal": 5,
  "expertTotal": 2,
  "requiredScoreCount": 4,
  "scoredCount": 2,
  "unscoredCount": 2,
  "noScoreCount": 2,
  "completionRate": "50.00",
  "categoryStats": [
    {
      "majorCategory": "艺术表演类集体项目",
      "requiredScoreCount": 2,
      "scoredCount": 1,
      "noScoreCount": 1
    }
  ]
}
```

## 11. 管理端回避 / 弃赛接口

### 11.1 查看无需评分情况

`GET /api/admin/exemptions`

权限：管理员

响应 `data`：

```json
{
  "abandonedPrograms": [],
  "sameSchoolConflicts": [
    {
      "expertId": 2,
      "expertName": "专家一",
      "programId": 2,
      "programCode": "SCDYZ26B01XA0002",
      "programName": "节目名称",
      "school": "示例学校",
      "schoolName": "示例学校",
      "reason": "SAME_SCHOOL_CONFLICT"
    }
  ]
}
```

### 11.2 更新节目免评状态

`POST /api/admin/exemptions`

权限：管理员

请求体：

```json
{
  "programId": 5,
  "status": -2
}
```

说明：

- 当前实现内部调用节目状态更新逻辑。
- `status=-2` 标记弃赛。
- `status=0` 恢复正常。
- 同校回避由专家学校和节目学校自动判断，不建议手工写入。

响应 `data`：返回更新后的节目对象。

## 12. 评分配置接口

### 12.1 获取评分配置

推荐路径：

`GET /api/admin/settings`

兼容路径：

`GET /api/settings/scoring`

权限：管理员

响应 `data`：

```json
{
  "id": 1,
  "minScore": "0.00",
  "maxScore": "100.00",
  "precision": 2,
  "allowEditAfterSubmit": false,
  "updatedBy": 1,
  "updatedAt": "2026-07-13 10:00:00"
}
```

### 12.2 修改评分配置

推荐路径：

`PATCH /api/admin/settings`

兼容路径：

`PATCH /api/settings/scoring`

权限：管理员

请求体：

```json
{
  "minScore": 0,
  "maxScore": 100,
  "allowEditAfterSubmit": false
}
```

规则：

- `minScore`、`maxScore` 最多两位小数。
- `minScore` 不能大于 `maxScore`。
- `allowEditAfterSubmit=false` 时，已提交评分不能修改。

响应 `data`：返回更新后的配置。

## 13. Excel 导出接口

### 13.1 下载 Excel

推荐路径：

`GET /api/admin/exports/{exportType}`

兼容路径：

`GET /api/exports/{exportType}`

权限：管理员

返回：Excel 文件流\
响应头：`Content-Disposition` 中包含文件名

`exportType` 支持：

| exportType       | 说明      |
| ---------------- | ------- |
| `scoreTable`     | 成绩表     |
| `score`          | 成绩表别名   |
| `achievement`    | 成绩表别名   |
| `expertSummary`  | 专家汇总表   |
| `expertScores`   | 专家汇总表别名 |
| `publicTable`    | 公示表     |
| `public`         | 公示表别名   |
| `notice`         | 公示表别名   |
| `formula`        | 公示表别名   |
| `scoreDetails`   | 简单评分明细表 |
| `programSummary` | 简单节目汇总表 |

说明：上述模板别名之外的 `exportType` 会走简单导出逻辑；正式前端当前使用 `scoreTable`。

查询参数：

| 参数              | 类型            | 必填 | 说明          |
| --------------- | ------------- | -- | ----------- |
| `title`         | string        | 否  | 文件和表头中的项目标题 |
| `keyword`       | string        | 否  | 单个关键字       |
| `keywords`      | string        | 否  | 多关键字，英文逗号分隔 |
| `majorCategory` | string        | 否  | 大类          |
| `subCategory`   | string        | 否  | 子类          |
| `group`         | string        | 否  | 组别          |
| `status`        | string/number | 否  | 节目状态        |

Apifox 测试示例：

```http
GET /api/admin/exports/scoreTable?title=艺术表演类集体项目-班级合唱-甲组
Authorization: Bearer {{adminToken}}
```

下载后文件名由后端响应头决定。

## 14. 前端当前实际使用接口

| 页面    | 动作       | 接口                                   |
| ----- | -------- | ------------------------------------ |
| 登录页   | 登录       | `POST /api/auth/login`                   |
| 专家评分页 | 加载节目     | `GET /api/expert/programs`               |
| 专家评分页 | 保存草稿     | `POST /api/expert/scores/save`           |
| 专家评分页 | 提交评分     | `POST /api/expert/scores/submit`         |
| 管理导出页 | 加载项目     | `GET /api/admin/programs?pageSize=10000` |
| 管理导出页 | 标记弃赛     | `PATCH /api/admin/programs/{programId}`  |
| 管理导出页 | 恢复正常     | `PATCH /api/admin/programs/{programId}`  |
| 管理导出页 | 下载 Excel | `GET /api/admin/exports/scoreTable`      |
| 任意页面  | 退出       | `POST /api/auth/logout`                  |

## 15. 建议 Apifox 测试顺序

1. 调用 `POST /api/auth/login`，使用 `admin / Admin@123`，保存 `data.accessToken` 到 `adminToken`。
2. 调用 `GET /api/admin/programs?pageSize=10000`，确认有节目数据。
3. 调用 `GET /api/admin/exports/scoreTable`，确认能下载 Excel。
4. 调用 `POST /api/auth/login`，使用 `expert01 / Expert@123`，保存 `data.accessToken` 到 `expertToken`。
5. 调用 `GET /api/expert/programs`，找到一个 `status=0` 的节目 ID。
6. 调用 `POST /api/expert/scores/save`，传 `programId` 和 `score`。
7. 调用 `POST /api/expert/scores/submit`，提交该节目。
8. 再次调用 `GET /api/expert/programs`，确认对应节目变为 `status=2`、`scoreStatus=SUBMITTED`。

## 16. 注意事项

- 专家保存/提交评分必须使用 `programId`，不是节目编码 `code`。
- 分数范围为 0-100，最多两位小数。
- 弃赛和同校回避不计入平均分。
- 同校回避由后端根据专家学校和节目学校自动计算，前端不应伪造状态。
- 导出接口返回的是文件流，Apifox 中需要使用“下载文件”方式查看。
- `/api/programs`、`/api/experts`、`/api/assignments`、`/api/exports/{type}` 是兼容路径；新前端优先使用 `/api/admin/*` 路径。


