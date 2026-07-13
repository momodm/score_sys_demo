import json
from collections import defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.contrib.auth.hashers import make_password
from django.db import transaction
from django.db.models import Avg, Q
from django.utils import timezone

from .models import (
    NoScoreReason,
    ProgramStatus,
    ScoreStatus,
    ScoringAssignment,
    ScoringConfig,
    ScoringExpert,
    ScoringOperationLog,
    ScoringProgram,
    ScoringScore,
    UserRole,
    UserStatus,
)
from .security import AppError


TWO_PLACES = Decimal("0.01")


def ok(data=None):
    return {"code": 0, "message": "success", "data": data if data is not None else {}}


def upper_status(value):
    return value.upper() if value else value


def lower_status(value):
    if value is None:
        return value
    text = str(value).strip()
    if text == "-2":
        return ProgramStatus.ABANDONED
    if text in {"0", "1", "2"}:
        return ProgramStatus.NORMAL
    return text.lower()


def lower_user_status(value):
    if value is None:
        return value
    text = str(value).strip().lower()
    if text in {"1", "enabled", "enable"}:
        return UserStatus.ENABLED
    if text in {"0", "disabled", "disable"}:
        return UserStatus.DISABLED
    return text


def frontend_user_role(user):
    return "exporter" if user.role == UserRole.ADMIN else "expert"


def frontend_program_status(program):
    return -2 if program.status == ProgramStatus.ABANDONED else 0


def frontend_score_status(score_status, reason=None):
    if score_status == ScoreStatus.DRAFT:
        return 1
    if score_status == ScoreStatus.SUBMITTED:
        return 2
    if score_status == ScoreStatus.NO_SCORE:
        if reason == NoScoreReason.ABANDONED:
            return -2
        if reason == NoScoreReason.SAME_SCHOOL_CONFLICT:
            return -3
        return -1
    return 0


def payload_account(payload):
    account = getattr(payload, "account", None) or getattr(payload, "username", None)
    if account is None:
        return None
    account = str(account).strip()
    return account or None


def payload_school_name(payload):
    return getattr(payload, "schoolName", None) or getattr(payload, "school", None)


def normalize_school_name(value):
    if not value:
        return ""
    return "".join(str(value).split())


def is_same_school(expert, program):
    return bool(
        normalize_school_name(expert.school_name)
        and normalize_school_name(expert.school_name)
        == normalize_school_name(program.school_name)
    )


def get_config():
    config = ScoringConfig.objects.order_by("id").first()
    if config:
        return config
    now = timezone.now()
    return ScoringConfig.objects.create(
        min_score=Decimal("0.00"),
        max_score=Decimal("100.00"),
        score_precision=2,
        allow_edit_after_submit=False,
        created_at=now,
        updated_at=now,
    )


def log_operation(operator, action, target_type, target_id=None, detail=None):
    operator_type = "system"
    operator_id = None
    if operator is not None:
        operator_type = operator.role
        operator_id = operator.id
    ScoringOperationLog.objects.create(
        operator_type=operator_type,
        operator_id=operator_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=json.dumps(detail or {}, ensure_ascii=False),
        created_at=timezone.now(),
    )


def validate_score(value):
    if value is None:
        raise AppError("VALIDATION_ERROR", "分数不能为空", status=400)
    try:
        score = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise AppError("VALIDATION_ERROR", "分数格式不正确", status=400)
    if score.as_tuple().exponent < -2:
        raise AppError("VALIDATION_ERROR", "分数最多保留两位小数", status=400)
    config = get_config()
    score = score.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    if score < config.min_score or score > config.max_score:
        raise AppError(
            "VALIDATION_ERROR",
            f"分数必须在 {config.min_score} 到 {config.max_score} 之间",
            status=400,
        )
    return score


def serialize_program(program, average_score=None, rank=None):
    return {
        "id": program.id,
        "code": program.code,
        "hardCode": program.hard_code,
        "name": program.name,
        "majorCategory": program.major_category,
        "subCategory": program.sub_category,
        "detailCategory": program.detail_category,
        "teamType": program.team_type,
        "group": program.group_name,
        "school": program.school_name,
        "schoolName": program.school_name,
        "orderNo": program.order_no or 0,
        "status": frontend_program_status(program),
        "programStatus": upper_status(program.status),
        "averageScore": average_score,
        "score": average_score,
        "rank": rank,
        "award": None,
        "participantCount": 0,
        "judges": [],
    }


def serialize_expert(user):
    return {
        "id": user.id,
        "name": user.name,
        "account": user.username,
        "username": user.username,
        "role": frontend_user_role(user),
        "roleCode": user.api_role,
    }


def score_effective_state(expert, program, score_row=None):
    if program.status == ProgramStatus.ABANDONED:
        return None, ScoreStatus.NO_SCORE, NoScoreReason.ABANDONED, None, None
    if is_same_school(expert, program):
        return None, ScoreStatus.NO_SCORE, NoScoreReason.SAME_SCHOOL_CONFLICT, None, None
    if not score_row:
        return None, ScoreStatus.UNSCORED, None, None, None
    return (
        score_row.score,
        score_row.status,
        score_row.no_score_reason,
        score_row.comment,
        score_row.submitted_at.isoformat(sep=" ") if score_row.submitted_at else None,
    )


def assignment_programs_for_expert(expert, status=None):
    assignments = (
        ScoringAssignment.objects.filter(expert=expert)
        .select_related("program")
        .order_by("program__order_no", "program__id")
    )
    scores = {
        item.program_id: item
        for item in ScoringScore.objects.filter(expert=expert, program_id__in=[a.program_id for a in assignments])
    }
    rows = []
    for assignment in assignments:
        program = assignment.program
        score, score_status, reason, comment, submitted_at = score_effective_state(
            expert, program, scores.get(program.id)
        )
        if status and upper_status(score_status) != status.upper():
            continue
        row = serialize_program(program)
        row.update(
            {
                "assignmentId": assignment.id,
                "score": score,
                "status": frontend_score_status(score_status, reason),
                "scoreStatus": upper_status(score_status),
                "noScoreReason": upper_status(reason),
                "comment": comment,
                "submittedAt": submitted_at,
            }
        )
        rows.append(row)
    return rows


def mark_no_score(expert, program, reason, operator=None):
    now = timezone.now()
    score_row, _ = ScoringScore.objects.get_or_create(
        expert=expert,
        program=program,
        defaults={"created_at": now},
    )
    changed = (
        score_row.score is not None
        or score_row.status != ScoreStatus.NO_SCORE
        or score_row.no_score_reason != reason
    )
    score_row.score = None
    score_row.comment = None
    score_row.status = ScoreStatus.NO_SCORE
    score_row.no_score_reason = reason
    score_row.submitted_at = None
    score_row.updated_at = now
    score_row.save(
        update_fields=[
            "score",
            "comment",
            "status",
            "no_score_reason",
            "submitted_at",
            "updated_at",
        ]
    )
    if changed:
        log_operation(
            operator,
            "mark_no_score",
            "score",
            score_row.id,
            {"expertId": expert.id, "programId": program.id, "reason": reason},
        )
    return score_row


def ensure_assignment(expert, program_id):
    try:
        return ScoringAssignment.objects.select_related("program").get(
            expert=expert,
            program_id=program_id,
        )
    except ScoringAssignment.DoesNotExist:
        raise AppError("FORBIDDEN", "该节目未分配给当前专家", status=403)


def ensure_program_can_score(expert, program):
    if program.status == ProgramStatus.ABANDONED:
        mark_no_score(expert, program, NoScoreReason.ABANDONED, operator=expert)
        raise AppError("BUSINESS_ERROR", "弃赛节目无需评分", status=400)
    if is_same_school(expert, program):
        mark_no_score(expert, program, NoScoreReason.SAME_SCHOOL_CONFLICT, operator=expert)
        raise AppError("BUSINESS_ERROR", "同校回避节目无需评分", status=400)


def required_assignments(expert):
    items = (
        ScoringAssignment.objects.filter(expert=expert)
        .select_related("program")
        .order_by("program__order_no", "program__id")
    )
    return [
        item
        for item in items
        if item.program.status != ProgramStatus.ABANDONED and not is_same_school(expert, item.program)
    ]


@transaction.atomic
def save_score_items(expert, items, submit=False):
    now = timezone.now()
    config = get_config()
    saved_ids = []
    for item in items or []:
        assignment = ensure_assignment(expert, item.programId)
        program = assignment.program
        ensure_program_can_score(expert, program)
        score_value = validate_score(item.score)
        score_row, created = ScoringScore.objects.get_or_create(
            expert=expert,
            program=program,
            defaults={"created_at": now},
        )
        if (
            score_row.status == ScoreStatus.SUBMITTED
            and not config.allow_edit_after_submit
            and (score_row.score != score_value or score_row.comment != item.comment)
        ):
            raise AppError("BUSINESS_ERROR", "评分已提交，当前设置不允许修改", status=400)
        old_value = str(score_row.score) if score_row.score is not None else None
        score_row.score = score_value
        score_row.comment = item.comment
        score_row.status = ScoreStatus.SUBMITTED if submit else ScoreStatus.DRAFT
        score_row.no_score_reason = None
        score_row.submitted_at = now if submit else score_row.submitted_at
        score_row.updated_at = now
        score_row.save()
        saved_ids.append(score_row.id)
        action = "score_submit" if submit else "score_draft"
        if not created and old_value is not None and old_value != str(score_value):
            action = "score_modify"
        log_operation(
            expert,
            action,
            "score",
            score_row.id,
            {
                "programId": program.id,
                "oldScore": old_value,
                "newScore": str(score_value),
                "status": score_row.status,
            },
        )

    if submit:
        missing = []
        for assignment in required_assignments(expert):
            score_row = ScoringScore.objects.filter(
                expert=expert,
                program=assignment.program,
                score__isnull=False,
                status__in=[ScoreStatus.DRAFT, ScoreStatus.SUBMITTED],
            ).first()
            if not score_row:
                missing.append(
                    {
                        "programId": assignment.program.id,
                        "code": assignment.program.code,
                        "name": assignment.program.name,
                    }
                )
        if missing:
            raise AppError("BUSINESS_ERROR", "仍有应评分节目未评分，不能提交", status=400, errors=missing)
        rows = ScoringScore.objects.filter(
            expert=expert,
            program_id__in=[item.program_id for item in required_assignments(expert)],
            score__isnull=False,
        )
        for row in rows:
            if row.status == ScoreStatus.SUBMITTED and not config.allow_edit_after_submit:
                continue
            row.status = ScoreStatus.SUBMITTED
            row.submitted_at = now
            row.updated_at = now
            row.save(update_fields=["status", "submitted_at", "updated_at"])
            saved_ids.append(row.id)

    return {
        "savedCount": len(set(saved_ids)),
        "submitted": submit,
        "programs": assignment_programs_for_expert(expert),
    }


def program_queryset(keyword=None, major_category=None, sub_category=None, group=None, status=None):
    queryset = ScoringProgram.objects.all().order_by("order_no", "id")
    if keyword:
        queryset = queryset.filter(
            Q(code__icontains=keyword)
            | Q(name__icontains=keyword)
            | Q(major_category__icontains=keyword)
            | Q(sub_category__icontains=keyword)
            | Q(detail_category__icontains=keyword)
        )
    if major_category:
        queryset = queryset.filter(major_category=major_category)
    if sub_category:
        queryset = queryset.filter(sub_category=sub_category)
    if group:
        queryset = queryset.filter(group_name=group)
    if status:
        queryset = queryset.filter(status=lower_status(status))
    return queryset


def paginate(queryset, page=1, page_size=20):
    page = max(int(page or 1), 1)
    page_size = min(max(int(page_size or 20), 1), 200)
    total = queryset.count()
    start = (page - 1) * page_size
    return list(queryset[start : start + page_size]), {"page": page, "pageSize": page_size, "total": total}


def score_summary_maps(programs):
    program_ids = [program.id for program in programs]
    averages = {
        row["program_id"]: row["avg_score"]
        for row in ScoringScore.objects.filter(
            program_id__in=program_ids,
            status=ScoreStatus.SUBMITTED,
            score__isnull=False,
        )
        .values("program_id")
        .annotate(avg_score=Avg("score"))
    }
    buckets = defaultdict(list)
    for program in programs:
        avg = averages.get(program.id)
        if avg is not None and program.status == ProgramStatus.NORMAL:
            buckets[(program.major_category, program.group_name)].append((program.id, avg))
    ranks = {}
    for values in buckets.values():
        values.sort(key=lambda item: item[1], reverse=True)
        previous_score = None
        previous_rank = 0
        for index, (program_id, avg) in enumerate(values, start=1):
            rank = previous_rank if previous_score == avg else index
            ranks[program_id] = rank
            previous_score = avg
            previous_rank = rank
    return averages, ranks


def list_programs(keyword=None, major_category=None, sub_category=None, group=None, status=None, page=1, page_size=20):
    queryset = program_queryset(keyword, major_category, sub_category, group, status)
    page_rows, page_info = paginate(queryset, page, page_size)
    averages, ranks = score_summary_maps(page_rows)
    return {
        "list": [
            serialize_program(program, averages.get(program.id), ranks.get(program.id))
            for program in page_rows
        ],
        **page_info,
    }


def assignment_state_counts(expert):
    rows = assignment_programs_for_expert(expert)
    assigned_count = len(rows)
    no_score_count = len([item for item in rows if item["scoreStatus"] == "NO_SCORE"])
    scored_count = len([item for item in rows if item["scoreStatus"] == "SUBMITTED"])
    required_count = assigned_count - no_score_count
    unscored_count = max(required_count - scored_count, 0)
    completion = Decimal("100.00") if required_count == 0 else Decimal(scored_count * 100 / required_count).quantize(TWO_PLACES)
    return {
        "assignedCount": assigned_count,
        "requiredScoreCount": required_count,
        "scoredCount": scored_count,
        "unscoredCount": unscored_count,
        "noScoreCount": no_score_count,
        "completionRate": completion,
    }


def list_experts(page=1, page_size=20):
    queryset = ScoringExpert.objects.all().order_by("role", "id")
    page_rows, page_info = paginate(queryset, page, page_size)
    rows = []
    for expert in page_rows:
        progress = assignment_state_counts(expert) if expert.role == UserRole.EXPERT else {}
        rows.append(
            {
                "id": expert.id,
                "name": expert.name,
                "account": expert.username,
                "username": expert.username,
                "role": frontend_user_role(expert),
                "roleCode": expert.api_role,
                "school": expert.school_name,
                "schoolName": expert.school_name,
                "title": expert.title,
                "status": 1 if expert.status == UserStatus.ENABLED else 0,
                "statusText": upper_status(expert.status),
                "lastLoginAt": expert.last_login_at.isoformat(sep=" ") if expert.last_login_at else None,
                **progress,
            }
        )
    return {"list": rows, **page_info}


def list_assignments(expert_id=None):
    queryset = ScoringAssignment.objects.select_related("expert", "program").order_by("expert_id", "program__order_no")
    if expert_id:
        queryset = queryset.filter(expert_id=expert_id)
    return [
        {
            "id": item.id,
            "expertId": item.expert_id,
            "expertName": item.expert.name,
            "programId": item.program_id,
            "programCode": item.program.code,
            "programName": item.program.name,
            "school": item.program.school_name,
            "schoolName": item.program.school_name,
            "assignMode": item.assign_mode,
            "assignValue": item.assign_value,
            "createdAt": item.created_at.isoformat(sep=" ") if item.created_at else None,
        }
        for item in queryset
    ]


def list_score_details(expert_id=None, program_id=None, status=None, page=1, page_size=20):
    assignments = ScoringAssignment.objects.select_related("expert", "program").order_by("program__order_no", "expert_id")
    if expert_id:
        assignments = assignments.filter(expert_id=expert_id)
    if program_id:
        assignments = assignments.filter(program_id=program_id)
    score_map = {
        (item.expert_id, item.program_id): item
        for item in ScoringScore.objects.filter(
            expert_id__in=list(assignments.values_list("expert_id", flat=True)),
            program_id__in=list(assignments.values_list("program_id", flat=True)),
        )
    }
    rows = []
    for assignment in assignments:
        score_row = score_map.get((assignment.expert_id, assignment.program_id))
        score, score_status, reason, comment, submitted_at = score_effective_state(
            assignment.expert, assignment.program, score_row
        )
        if status and upper_status(score_status) != status.upper():
            continue
        rows.append(
            {
                "expertId": assignment.expert_id,
                "expertName": assignment.expert.name,
                "programId": assignment.program_id,
                "programCode": assignment.program.code,
                "programName": assignment.program.name,
                "majorCategory": assignment.program.major_category,
                "group": assignment.program.group_name,
                "school": assignment.program.school_name,
                "schoolName": assignment.program.school_name,
                "score": score,
                "status": frontend_score_status(score_status, reason),
                "scoreStatus": upper_status(score_status),
                "noScoreReason": upper_status(reason),
                "comment": comment,
                "submittedAt": submitted_at,
            }
        )
    total = len(rows)
    page = max(int(page or 1), 1)
    page_size = min(max(int(page_size or 20), 1), 200)
    start = (page - 1) * page_size
    return {"list": rows[start : start + page_size], "page": page, "pageSize": page_size, "total": total}


def dashboard_data():
    experts = list(ScoringExpert.objects.filter(role=UserRole.EXPERT))
    program_total = ScoringProgram.objects.count()
    required = scored = no_score = 0
    category_stats = defaultdict(lambda: {"requiredScoreCount": 0, "scoredCount": 0, "noScoreCount": 0})
    for expert in experts:
        for row in assignment_programs_for_expert(expert):
            category = row["majorCategory"]
            if row["scoreStatus"] == "NO_SCORE":
                no_score += 1
                category_stats[category]["noScoreCount"] += 1
                continue
            required += 1
            category_stats[category]["requiredScoreCount"] += 1
            if row["scoreStatus"] == "SUBMITTED":
                scored += 1
                category_stats[category]["scoredCount"] += 1
    unscored = max(required - scored, 0)
    completion = Decimal("100.00") if required == 0 else Decimal(scored * 100 / required).quantize(TWO_PLACES)
    return {
        "programTotal": program_total,
        "expertTotal": len(experts),
        "requiredScoreCount": required,
        "scoredCount": scored,
        "unscoredCount": unscored,
        "noScoreCount": no_score,
        "completionRate": completion,
        "categoryStats": [
            {"majorCategory": key, **value}
            for key, value in sorted(category_stats.items(), key=lambda item: item[0] or "")
        ],
    }


@transaction.atomic
def update_program_status(program_id, status, operator, school_name=None):
    try:
        program = ScoringProgram.objects.get(id=program_id)
    except ScoringProgram.DoesNotExist:
        raise AppError("NOT_FOUND", "节目不存在", status=404)
    if school_name is not None:
        program.school_name = school_name
    if status:
        next_status = lower_status(status)
        if next_status not in {ProgramStatus.NORMAL, ProgramStatus.ABANDONED}:
            raise AppError("VALIDATION_ERROR", "节目状态不正确", status=400)
        program.status = next_status
    program.updated_at = timezone.now()
    program.save(update_fields=["school_name", "status", "updated_at"])
    if program.status == ProgramStatus.ABANDONED:
        for assignment in ScoringAssignment.objects.filter(program=program).select_related("expert"):
            mark_no_score(assignment.expert, program, NoScoreReason.ABANDONED, operator=operator)
    else:
        ScoringScore.objects.filter(
            program=program,
            status=ScoreStatus.NO_SCORE,
            no_score_reason=NoScoreReason.ABANDONED,
        ).update(score=None, status=ScoreStatus.UNSCORED, no_score_reason=None, submitted_at=None, updated_at=timezone.now())
    log_operation(operator, "program_update", "program", program.id, serialize_program(program))
    return serialize_program(program)


def list_exemptions():
    abandoned = [serialize_program(program) for program in ScoringProgram.objects.filter(status=ProgramStatus.ABANDONED)]
    conflicts = []
    for assignment in ScoringAssignment.objects.select_related("expert", "program"):
        if is_same_school(assignment.expert, assignment.program):
            conflicts.append(
                {
                    "expertId": assignment.expert_id,
                    "expertName": assignment.expert.name,
                    "programId": assignment.program_id,
                    "programCode": assignment.program.code,
                    "programName": assignment.program.name,
                    "school": assignment.program.school_name,
                    "schoolName": assignment.program.school_name,
                    "reason": "SAME_SCHOOL_CONFLICT",
                }
            )
    return {"abandonedPrograms": abandoned, "sameSchoolConflicts": conflicts}


@transaction.atomic
def update_settings(payload, operator):
    config = get_config()
    update_fields = ["updated_at"]
    if payload.minScore is not None:
        config.min_score = validate_setting_score(payload.minScore)
        update_fields.append("min_score")
    if payload.maxScore is not None:
        config.max_score = validate_setting_score(payload.maxScore)
        update_fields.append("max_score")
    if payload.allowEditAfterSubmit is not None:
        config.allow_edit_after_submit = payload.allowEditAfterSubmit
        update_fields.append("allow_edit_after_submit")
    if config.min_score > config.max_score:
        raise AppError("VALIDATION_ERROR", "最低分不能大于最高分", status=400)
    config.updated_by = operator
    config.updated_at = timezone.now()
    update_fields.append("updated_by")
    config.save(update_fields=update_fields)
    log_operation(operator, "config_update", "config", config.id, settings_dict(config))
    return settings_dict(config)


def validate_setting_score(value):
    try:
        score = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise AppError("VALIDATION_ERROR", "分数配置格式不正确", status=400)
    if score.as_tuple().exponent < -2:
        raise AppError("VALIDATION_ERROR", "分数配置最多保留两位小数", status=400)
    return score.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def settings_dict(config=None):
    config = config or get_config()
    return {
        "id": config.id,
        "minScore": config.min_score,
        "maxScore": config.max_score,
        "precision": config.score_precision,
        "allowEditAfterSubmit": config.allow_edit_after_submit,
        "updatedBy": config.updated_by_id,
        "updatedAt": config.updated_at.isoformat(sep=" ") if config.updated_at else None,
    }


@transaction.atomic
def create_expert(payload, operator):
    account = payload_account(payload)
    if not account:
        raise AppError("VALIDATION_ERROR", "账号不能为空", status=400)
    if ScoringExpert.objects.filter(username=account).exists():
        raise AppError("VALIDATION_ERROR", "账号已存在", status=400)
    now = timezone.now()
    password = payload.password or "Expert@123"
    school_name = payload_school_name(payload)
    expert = ScoringExpert.objects.create(
        name=payload.name,
        username=account,
        password_hash=make_password(password),
        role=UserRole.EXPERT,
        school_name=school_name,
        title=payload.title,
        status=lower_user_status(payload.status),
        created_at=now,
        updated_at=now,
    )
    log_operation(operator, "expert_create", "expert", expert.id, {"account": expert.username})
    data = list_experts(page=1, page_size=200)["list"]
    created = next(item for item in data if item["id"] == expert.id)
    created["defaultPassword"] = password if payload.password is None else None
    return created


@transaction.atomic
def update_expert(expert_id, payload, operator):
    try:
        expert = ScoringExpert.objects.get(id=expert_id)
    except ScoringExpert.DoesNotExist:
        raise AppError("NOT_FOUND", "专家不存在", status=404)
    update_fields = ["updated_at"]
    if payload.name is not None:
        expert.name = payload.name
        update_fields.append("name")
    school_name = payload_school_name(payload)
    if school_name is not None:
        expert.school_name = school_name
        update_fields.append("school_name")
    if payload.status is not None:
        next_status = lower_user_status(payload.status)
        if next_status not in {UserStatus.ENABLED, UserStatus.DISABLED}:
            raise AppError("VALIDATION_ERROR", "专家状态不正确", status=400)
        expert.status = next_status
        update_fields.append("status")
    if payload.title is not None:
        expert.title = payload.title
        update_fields.append("title")
    expert.updated_at = timezone.now()
    expert.save(update_fields=update_fields)
    log_operation(operator, "expert_update", "expert", expert.id, {"account": expert.username})
    return next(item for item in list_experts(page=1, page_size=200)["list"] if item["id"] == expert.id)
