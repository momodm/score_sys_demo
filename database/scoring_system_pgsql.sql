-- ============================================================
-- 评分系统数据库建表脚本 — PostgreSQL 9.2.4 版
-- 来源：由 MySQL 版转换 + 按需求文档 v2 修正设计
-- ============================================================
-- 转换说明：
--   ✓ AUTO_INCREMENT → BIGSERIAL
--   ✓ TINYINT(1)     → SMALLINT（PG 无 TINYINT）
--   ✓ ON UPDATE      → 移除（PG 不支持，由应用层处理）
--   ✓ COMMENT ON     → 用独立的 COMMENT ON 语句
--   ✓ UNIQUE KEY     → UNIQUE 约束
--   ✓ JSON           → PG 原生 JSON 类型（9.2 支持）
-- ============================================================


-- ============================================================
-- 一、引用原系统的表（只读不改，保留供参考）
-- ============================================================

CREATE TABLE IF NOT EXISTS school (
    id              BIGSERIAL PRIMARY KEY,
    user_id         INTEGER,
    school_code     VARCHAR(100),
    school_name     VARCHAR(200) NOT NULL,
    school_profile  TEXT,
    province        VARCHAR(100),
    address         VARCHAR(300),
    remark          TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
COMMENT ON TABLE  school               IS '学校信息表（引用原系统）';
COMMENT ON COLUMN school.id            IS '学校唯一主键 ID';
COMMENT ON COLUMN school.user_id       IS '对应管理员用户 id';
COMMENT ON COLUMN school.school_code   IS '学校编码';
COMMENT ON COLUMN school.school_name   IS '学校名称';
COMMENT ON COLUMN school.school_profile IS '学校简介';
COMMENT ON COLUMN school.province      IS '所属省份';
COMMENT ON COLUMN school.address       IS '详细地址';
COMMENT ON COLUMN school.remark        IS '备注';
COMMENT ON COLUMN school.created_at    IS '创建时间';
COMMENT ON COLUMN school.updated_at    IS '更新时间';

CREATE TABLE IF NOT EXISTS person (
    id              BIGSERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    user_id         INTEGER,
    number          VARCHAR(100),
    card            VARCHAR(20),
    age             INTEGER,
    nation          VARCHAR(50),
    gender          VARCHAR(10),
    phone           VARCHAR(20),
    job             VARCHAR(100),
    region          VARCHAR(100),
    school          BIGINT REFERENCES school(id),
    grade           VARCHAR(50),
    department      VARCHAR(100),
    category        VARCHAR(100),
    major           VARCHAR(100),
    "group"         VARCHAR(100),
    remark          TEXT,
    job_title       VARCHAR(100),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
COMMENT ON TABLE  person               IS '人员信息表（引用原系统）';
COMMENT ON COLUMN person.id            IS '人员唯一主键 ID';
COMMENT ON COLUMN person.name          IS '姓名';
COMMENT ON COLUMN person.user_id       IS '关联管理员用户 id';
COMMENT ON COLUMN person.number        IS '编号 / 参赛编号';
COMMENT ON COLUMN person.card          IS '身份证号';
COMMENT ON COLUMN person.age           IS '年龄';
COMMENT ON COLUMN person.nation        IS '民族';
COMMENT ON COLUMN person.gender        IS '性别';
COMMENT ON COLUMN person.phone         IS '联系电话';
COMMENT ON COLUMN person.job           IS '职业 / 身份';
COMMENT ON COLUMN person.region        IS '所属地区';
COMMENT ON COLUMN person.school        IS '所属学校（关联 school 表 id）';
COMMENT ON COLUMN person.grade         IS '年级';
COMMENT ON COLUMN person.department    IS '院系 / 部门';
COMMENT ON COLUMN person.category      IS '参赛类别';
COMMENT ON COLUMN person.major         IS '专业';
COMMENT ON COLUMN person."group"       IS '组别';
COMMENT ON COLUMN person.remark        IS '备注';
COMMENT ON COLUMN person.job_title     IS '职称';
COMMENT ON COLUMN person.created_at    IS '创建时间';
COMMENT ON COLUMN person.updated_at    IS '更新时间';


-- ============================================================
-- 二、评分系统新建表（按需求文档 v2 设计，共 7 张）
-- ============================================================
-- 设计依据：
--   §2   Excel 编码总览与编码规则
--   §3   用户角色与权限
--   §4   核心业务规则（弃赛、同校回避、评分口径）
--   §5   核心业务流程（分配管理、评分流程）
--   §9   核心数据结构（Program/Expert/Assignment/Score/ScoringRule）
--   §12  操作日志
-- ============================================================

----------------------------------------------------------------------
-- 2-1. 评分项目表（Program）
-- 来源：需求文档 §2.3 项目字段 + §9 Program interface
-- 说明：
--   每行对应一个可评分的项目条目。
--   MVP 阶段从 Excel"编码总览"导入 105 条（code = hard_code）；
--   接入真实数据后，每所学校报送的每一条记录占一行（code = standard_code）。
----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scoring_programs (
    id                  BIGSERIAL PRIMARY KEY,
    code                VARCHAR(64) NOT NULL,
    hard_code           VARCHAR(64) NOT NULL,
    name                VARCHAR(200) NOT NULL,
    major_category      VARCHAR(100) NOT NULL,
    sub_category        VARCHAR(100),
    detail_category     VARCHAR(200),
    team_type           VARCHAR(20),
    group_name          VARCHAR(20),
    school_name         VARCHAR(200),
    order_no            INTEGER DEFAULT 0,
    status              VARCHAR(20) NOT NULL DEFAULT 'normal',
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX idx_programs_code ON scoring_programs (code);
CREATE INDEX idx_programs_hard_code ON scoring_programs (hard_code);
CREATE INDEX idx_programs_major_cat ON scoring_programs (major_category);
CREATE INDEX idx_programs_status ON scoring_programs (status);

COMMENT ON TABLE  scoring_programs                   IS '评分项目表 — 对应需求文档 §9 Program；从 Excel"编码总览"导入';
COMMENT ON COLUMN scoring_programs.id                IS '主键 ID';
COMMENT ON COLUMN scoring_programs.code              IS '完整标准编码。MVP 阶段 = hard_code（如 SCDYZ26B01XA）；接入真实数据后 = hard_code + soft_code（如 SCDYZ26B01XA0001）';
COMMENT ON COLUMN scoring_programs.hard_code         IS '硬编码（Excel 新编号），如 SCDYZ26B01XA。多个条目可共享同一 hard_code（多校报送同类别）';
COMMENT ON COLUMN scoring_programs.name              IS '项目显示名称，如"声乐/合唱/集体/甲组"，对应需求文档 §6.1 表格"项目名称"列';
COMMENT ON COLUMN scoring_programs.major_category    IS '项目大类 — 对应六类页面：一、艺术表演类（集体项目）/ 二、艺术表演类（个人项目）/ 三、艺术作品类（学生作品）/ 四、艺术作品类（高校校长作品）/ 五、艺术实践工作坊 / 六、高校美育改革创新优秀成果';
COMMENT ON COLUMN scoring_programs.sub_category      IS '项目子类：声乐、器乐、舞蹈、戏剧（戏曲）、朗诵、绘画、书法、篆刻、摄影、设计、影视、艺术与科技、学术论文、教学改革案例等';
COMMENT ON COLUMN scoring_programs.detail_category   IS '项目细分：合唱、小合唱或表演唱、国画、独唱-美声、学术论文主题等（Excel"项目细分"列）';
COMMENT ON COLUMN scoring_programs.team_type         IS '集体/个人/-（Excel"集体/个人"列）';
COMMENT ON COLUMN scoring_programs.group_name        IS '组别：甲组/乙组/校长/-（Excel"组别"列）';
COMMENT ON COLUMN scoring_programs.school_name       IS '所属学校名称。用于同校回避判断（§4.3），与 scoring_experts.school_name 比对';
COMMENT ON COLUMN scoring_programs.order_no          IS '排序号，控制显示顺序（对应需求文档 §9 Program.orderNo）';
COMMENT ON COLUMN scoring_programs.status            IS '项目状态：normal=正常（默认）, abandoned=弃赛（§4.2）。弃赛项目不计入应评分数量';
COMMENT ON COLUMN scoring_programs.created_at        IS '创建时间';
COMMENT ON COLUMN scoring_programs.updated_at        IS '更新时间';

----------------------------------------------------------------------
-- 2-2. 专家/评分管理端用户表（Expert）
-- 来源：需求文档 §3 用户角色 + §9 Expert interface
-- 说明：
--   同一张表存储"专家"和"评分管理端用户"两种角色，通过 role 字段区分。
--   school_name 用于同校回避规则（§4.3）。
----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scoring_experts (
    id              BIGSERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    username        VARCHAR(100) NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    role            VARCHAR(20) NOT NULL DEFAULT 'expert',
    school_name     VARCHAR(200),
    phone           VARCHAR(20),
    email           VARCHAR(100),
    title           VARCHAR(100),
    status          VARCHAR(20) NOT NULL DEFAULT 'enabled',
    last_login_at   TIMESTAMP,
    login_count     INTEGER DEFAULT 0,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX idx_experts_username ON scoring_experts (username);
CREATE INDEX idx_experts_role ON scoring_experts (role);

COMMENT ON TABLE  scoring_experts                 IS '专家/评分管理端用户表 — 对应需求文档 §9 Expert；§3 两种角色均存储于此';
COMMENT ON COLUMN scoring_experts.id              IS '主键 ID';
COMMENT ON COLUMN scoring_experts.name            IS '姓名';
COMMENT ON COLUMN scoring_experts.username        IS '登录用户名（对应 §9 Expert.account），唯一';
COMMENT ON COLUMN scoring_experts.password_hash   IS '加密密码';
COMMENT ON COLUMN scoring_experts.role            IS '角色：expert=专家（默认）, admin=评分管理端用户（§3）。expert 仅评分；admin 可进行项目管理/分配/配置等操作';
COMMENT ON COLUMN scoring_experts.school_name     IS '所属学校/单位名称。用于同校回避判断（§4.3），与 scoring_programs.school_name 比对';
COMMENT ON COLUMN scoring_experts.phone           IS '手机号';
COMMENT ON COLUMN scoring_experts.email           IS '邮箱';
COMMENT ON COLUMN scoring_experts.title           IS '职称/头衔';
COMMENT ON COLUMN scoring_experts.status          IS '状态：enabled=启用（默认）, disabled=停用（对应 §9 Expert.status）';
COMMENT ON COLUMN scoring_experts.last_login_at   IS '最后登录时间';
COMMENT ON COLUMN scoring_experts.login_count     IS '累计登录次数';
COMMENT ON COLUMN scoring_experts.created_at      IS '创建时间';
COMMENT ON COLUMN scoring_experts.updated_at      IS '更新时间';

----------------------------------------------------------------------
-- 2-3. 分配关系表（Assignment）
-- 来源：需求文档 §5.1.7 分配规则 + §9 Assignment interface
-- 说明：
--   记录专家与项目的分配关系。支持按大类/子类/细分/组别/编码五种分配方式。
--   一个分配动作可能生成多条记录（一对多展开）。
----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scoring_assignments (
    id              BIGSERIAL PRIMARY KEY,
    expert_id       BIGINT NOT NULL REFERENCES scoring_experts(id),
    program_id      BIGINT NOT NULL REFERENCES scoring_programs(id),
    assign_mode     VARCHAR(30) NOT NULL,
    assign_value    VARCHAR(200),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX idx_assignments_unique ON scoring_assignments (expert_id, program_id);
CREATE INDEX idx_assignments_expert ON scoring_assignments (expert_id);
CREATE INDEX idx_assignments_program ON scoring_assignments (program_id);

COMMENT ON TABLE  scoring_assignments                   IS '分配关系表 — 对应需求文档 §9 Assignment。记录专家与项目的多对多映射';
COMMENT ON COLUMN scoring_assignments.id                IS '主键 ID';
COMMENT ON COLUMN scoring_assignments.expert_id         IS '专家 ID（关联 scoring_experts.id）';
COMMENT ON COLUMN scoring_assignments.program_id        IS '项目 ID（关联 scoring_programs.id）';
COMMENT ON COLUMN scoring_assignments.assign_mode       IS '分配方式：majorCategory（按大类）、subCategory（按子类）、detailCategory（按细分）、group（按组别）、manual（手动按具体编码）。对应 §5.1.7 五种分配模式';
COMMENT ON COLUMN scoring_assignments.assign_value      IS '分配时的筛选值，如 assign_mode=majorCategory 时值为"一、艺术表演类"，assign_mode=subCategory 时值为"声乐"';
COMMENT ON COLUMN scoring_assignments.created_at        IS '创建时间（=分配时间）';

----------------------------------------------------------------------
-- 2-4. 评分记录表（Score）
-- 来源：需求文档 §4.1/4.2/4.3 业务规则 + §9 Score interface
-- 说明：
--   核心业务表，记录每个专家对每个项目的评分。
--   score=null + status=no_score + no_score_reason 表示"无需评分"（弃赛或同校回避）。
--   score=null + status=unscored 表示尚未评分。
----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scoring_scores (
    id              BIGSERIAL PRIMARY KEY,
    expert_id       BIGINT NOT NULL REFERENCES scoring_experts(id),
    program_id      BIGINT NOT NULL REFERENCES scoring_programs(id),
    score           DECIMAL(5,2),
    comment         TEXT,
    status          VARCHAR(20) NOT NULL DEFAULT 'unscored',
    no_score_reason VARCHAR(30),
    submitted_at    TIMESTAMP,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX idx_scores_unique ON scoring_scores (expert_id, program_id);
CREATE INDEX idx_scores_expert ON scoring_scores (expert_id);
CREATE INDEX idx_scores_program ON scoring_scores (program_id);
CREATE INDEX idx_scores_status ON scoring_scores (status);

COMMENT ON TABLE  scoring_scores                     IS '评分记录表 — 对应需求文档 §9 Score。核心业务表，每行记录一个专家对一个项目的评分';
COMMENT ON COLUMN scoring_scores.id                  IS '主键 ID';
COMMENT ON COLUMN scoring_scores.expert_id           IS '专家 ID（关联 scoring_experts.id）';
COMMENT ON COLUMN scoring_scores.program_id          IS '项目 ID（关联 scoring_programs.id）';
COMMENT ON COLUMN scoring_scores.score               IS '评分数值，保留两位小数。null=未评分或无需评分（§4.1.6）。弃赛和同校回避不得填 0（§4.1.7）';
COMMENT ON COLUMN scoring_scores.comment              IS '评语（可选字段，需求文档未强制要求）';
COMMENT ON COLUMN scoring_scores.status              IS '评分状态：unscored=未评分（默认）、draft=已保存草稿、submitted=已提交（锁定）、no_score=无需评分（弃赛/回避）。对应 §10.2 状态优先级';
COMMENT ON COLUMN scoring_scores.no_score_reason     IS '无需评分原因。仅 status=no_score 时有值：abandoned=弃赛（§4.2）、same_school_conflict=同校回避（§4.3）';
COMMENT ON COLUMN scoring_scores.submitted_at        IS '提交时间。仅 status=submitted 时有值';
COMMENT ON COLUMN scoring_scores.created_at          IS '创建时间';
COMMENT ON COLUMN scoring_scores.updated_at          IS '更新时间';

----------------------------------------------------------------------
-- 2-5. 评分配置表（ScoringRule）
-- 来源：需求文档 §4.1 评分分值规则 + §9 ScoringRule interface
-- 说明：
--   系统全局配置，通常仅一条记录。
--   评分范围 0-100，精度固定两位小数，提交后是否可修改由管理员控制。
----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scoring_config (
    id                      BIGSERIAL PRIMARY KEY,
    min_score               DECIMAL(5,2) NOT NULL DEFAULT 0,
    max_score               DECIMAL(5,2) NOT NULL DEFAULT 100,
    score_precision         SMALLINT NOT NULL DEFAULT 2,
    allow_edit_after_submit BOOLEAN NOT NULL DEFAULT FALSE,
    updated_by              BIGINT REFERENCES scoring_experts(id),
    created_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE  scoring_config                           IS '评分配置表 — 对应需求文档 §9 ScoringRule。全局评分规则，通常仅一条记录';
COMMENT ON COLUMN scoring_config.id                        IS '主键 ID';
COMMENT ON COLUMN scoring_config.min_score                 IS '最低分，默认 0（§4.1.1）';
COMMENT ON COLUMN scoring_config.max_score                 IS '最高分，默认 100（§4.1.1）';
COMMENT ON COLUMN scoring_config.score_precision           IS '小数位数，固定为 2（§4.1.2），系统强制保留两位小数';
COMMENT ON COLUMN scoring_config.allow_edit_after_submit   IS '提交后是否允许修改：false=锁定不可改（默认），true=可改（§4.1.8 备注）';
COMMENT ON COLUMN scoring_config.updated_by                IS '最后修改人（关联 scoring_experts.id）';
COMMENT ON COLUMN scoring_config.created_at                IS '创建时间';
COMMENT ON COLUMN scoring_config.updated_at                IS '更新时间';

----------------------------------------------------------------------
-- 2-6. 操作日志表
-- 来源：需求文档 §12 非功能需求
-- 说明：
--   追踪评分修改、弃赛标记、回避标记等关键操作，便于审计回溯。
----------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS scoring_operation_logs (
    id              BIGSERIAL PRIMARY KEY,
    operator_type   VARCHAR(20) NOT NULL,
    operator_id     BIGINT,
    action          VARCHAR(50) NOT NULL,
    target_type     VARCHAR(30) NOT NULL,
    target_id       BIGINT,
    detail          TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_logs_created ON scoring_operation_logs (created_at);
CREATE INDEX idx_logs_operator ON scoring_operation_logs (operator_type, operator_id);
CREATE INDEX idx_logs_target ON scoring_operation_logs (target_type, target_id);

COMMENT ON TABLE  scoring_operation_logs                   IS '操作日志表 — 对应需求文档 §12。追踪评分修改、弃赛标记、回避标记等操作';
COMMENT ON COLUMN scoring_operation_logs.id                IS '主键 ID';
COMMENT ON COLUMN scoring_operation_logs.operator_type     IS '操作者类型：expert / admin / system';
COMMENT ON COLUMN scoring_operation_logs.operator_id       IS '操作者 ID（关联 scoring_experts.id 或 system 时为 null）';
COMMENT ON COLUMN scoring_operation_logs.action            IS '操作类型：score_draft、score_submit、score_modify、mark_abandoned、mark_normal、mark_conflict、remove_conflict、config_update 等';
COMMENT ON COLUMN scoring_operation_logs.target_type       IS '操作对象类型：program / assignment / score / config';
COMMENT ON COLUMN scoring_operation_logs.target_id         IS '操作对象 ID';
COMMENT ON COLUMN scoring_operation_logs.detail            IS '操作详情（JSON 格式，记录变更前后值）';
COMMENT ON COLUMN scoring_operation_logs.created_at        IS '操作时间';


-- ============================================================
-- 三、与原始 MySQL 设计的主要差异说明
-- ============================================================
-- 设计问题		        | MySQL 原设计			    | 需求文档要求			    | 修正方案
-- ---------------------|---------------------------|---------------------------|-----------------------
-- 项目分类与编码		    | competition_categories    | hard_code + 6 大类		    | 合并为 scoring_programs
-- 		                | + entries 两张表		    | 直接从 Excel 导入		    | 一张扁平表
-- 编码追踪			    | 无编码字段			    | §2.4 hard+soft=standard	| 新增 code / hard_code
-- 项目显示名称/排序		| 无				        | §9 Program: name/orderNo	| 新增 name / order_no
-- 评分状态跟踪		    | scores 表无 status 字段	| 4 种状态(unscored/draft/  | 新增 status 字段
-- 		                | 				            | submitted/no_score)	    |
-- 无需评分原因		    | 无对应字段			    | abandoned /			    | 新增 no_score_reason
-- 		                | 				            | same_school_conflict	    |
-- 分配关系		        | judge_groups 间接映射	    | Assignment 直接专家⇄项目   | 新增 scoring_assignments
-- 评委分组		        | judge_groups + judges	    | 无分组概念(各专家独立)	    | 去掉分组，直接 scoring_experts
-- 用户角色			    | judges 表无角色区分	    | §3 两种角色(expert/admin)	| 新增 role 字段
-- 获奖等级/排名		    | score_summaries		    | 需求文档未要求			    | 去掉（可按需后续增加）
-- 去极值/奖比例		    | scoring_config 含大量字段	| 仅需 min/max/精度/可修改   | 精简配置字段
-- 操作日志		        | 无				        | §12 明确要求			    | 新增 scoring_operation_logs
-- ============================================================
