from urllib.parse import quote

from django.contrib.auth.hashers import check_password
from django.http import HttpResponse
from django.utils import timezone
from ninja import NinjaAPI

from . import exports, services
from .models import ScoringExpert, UserStatus
from .schemas import (
    ExpertCreateIn,
    ExpertPatchIn,
    ExemptionUpdateIn,
    LoginIn,
    ProgramPatchIn,
    ScoreSaveIn,
    ScoreSubmitIn,
    ScoringSettingIn,
)
from .security import AppError, auth, issue_token, require_admin, require_expert, touch_login


api = NinjaAPI(title="现场活动评分系统 API", version="0.1.0")


@api.exception_handler(AppError)
def app_error_handler(request, exc):
    body = {"code": exc.code, "message": exc.message}
    if exc.errors is not None:
        body["errors"] = exc.errors
    return api.create_response(request, body, status=exc.status)


@api.post("/auth/login")
def login(request, payload: LoginIn):
    account = payload.account or payload.username
    if not account:
        raise AppError("VALIDATION_ERROR", "账号不能为空", status=400)
    user = ScoringExpert.objects.filter(username=account).first()
    if not user or not check_password(payload.password, user.password_hash):
        raise AppError("UNAUTHORIZED", "账号或密码错误", status=401)
    if user.status != UserStatus.ENABLED:
        raise AppError("FORBIDDEN", "账号已停用", status=403)
    touch_login(user)
    access_token, expires_in = issue_token(user)
    refresh_token, _ = issue_token(user)
    return services.ok(
        {
            "accessToken": access_token,
            "refreshToken": refresh_token,
            "tokenType": "Bearer",
            "expiresIn": expires_in,
            "user": services.serialize_expert(user),
        }
    )


@api.get("/auth/me", auth=auth)
def me(request):
    return services.ok({"user": services.serialize_expert(request.auth)})


@api.post("/auth/logout", auth=auth)
def logout(request):
    return services.ok({"loggedOutAt": timezone.now().isoformat(sep=" ")})


def _program_list(request, keyword=None, majorCategory=None, subCategory=None, group=None, status=None, page=1, pageSize=20):
    require_admin(request.auth)
    return services.ok(
        services.list_programs(
            keyword=keyword,
            major_category=majorCategory,
            sub_category=subCategory,
            group=group,
            status=status,
            page=page,
            page_size=pageSize,
        )
    )


@api.get("/programs", auth=auth)
def programs(request, keyword: str = None, majorCategory: str = None, subCategory: str = None, group: str = None, status: str = None, page: int = 1, pageSize: int = 20):
    return _program_list(request, keyword, majorCategory, subCategory, group, status, page, pageSize)


@api.get("/admin/programs", auth=auth)
def admin_programs(request, keyword: str = None, majorCategory: str = None, subCategory: str = None, group: str = None, status: str = None, page: int = 1, pageSize: int = 20):
    return _program_list(request, keyword, majorCategory, subCategory, group, status, page, pageSize)


@api.patch("/programs/{program_id}", auth=auth)
def patch_program(request, program_id: int, payload: ProgramPatchIn):
    require_admin(request.auth)
    return services.ok(services.update_program_status(program_id, payload.status, request.auth, services.payload_school_name(payload)))


@api.patch("/admin/programs/{program_id}", auth=auth)
def patch_admin_program(request, program_id: int, payload: ProgramPatchIn):
    require_admin(request.auth)
    return services.ok(services.update_program_status(program_id, payload.status, request.auth, services.payload_school_name(payload)))


def _expert_list(request, page=1, pageSize=20):
    require_admin(request.auth)
    return services.ok(services.list_experts(page=page, page_size=pageSize))


@api.get("/experts", auth=auth)
def experts(request, page: int = 1, pageSize: int = 20):
    return _expert_list(request, page, pageSize)


@api.get("/admin/experts", auth=auth)
def admin_experts(request, page: int = 1, pageSize: int = 20):
    return _expert_list(request, page, pageSize)


@api.post("/experts", auth=auth)
def create_expert(request, payload: ExpertCreateIn):
    require_admin(request.auth)
    return services.ok(services.create_expert(payload, request.auth))


@api.post("/admin/experts", auth=auth)
def create_admin_expert(request, payload: ExpertCreateIn):
    require_admin(request.auth)
    return services.ok(services.create_expert(payload, request.auth))


@api.patch("/experts/{expert_id}", auth=auth)
def patch_expert(request, expert_id: int, payload: ExpertPatchIn):
    require_admin(request.auth)
    return services.ok(services.update_expert(expert_id, payload, request.auth))


@api.patch("/admin/experts/{expert_id}", auth=auth)
def patch_admin_expert(request, expert_id: int, payload: ExpertPatchIn):
    require_admin(request.auth)
    return services.ok(services.update_expert(expert_id, payload, request.auth))


@api.get("/assignments", auth=auth)
def assignments(request, expertId: int = None):
    require_admin(request.auth)
    return services.ok({"list": services.list_assignments(expert_id=expertId)})


@api.get("/admin/assignments", auth=auth)
def admin_assignments(request, expertId: int = None):
    require_admin(request.auth)
    return services.ok({"list": services.list_assignments(expert_id=expertId)})


@api.get("/expert/programs", auth=auth)
def expert_programs(request, status: str = None):
    require_expert(request.auth)
    return services.ok({"list": services.assignment_programs_for_expert(request.auth, status=status)})


@api.post("/expert/scores/save", auth=auth)
def save_scores(request, payload: ScoreSaveIn):
    require_expert(request.auth)
    return services.ok(services.save_score_items(request.auth, payload.items, submit=False))


@api.post("/expert/scores/submit", auth=auth)
def submit_scores(request, payload: ScoreSubmitIn):
    require_expert(request.auth)
    return services.ok(services.save_score_items(request.auth, payload.items or [], submit=True))


@api.get("/expert/records", auth=auth)
def expert_records(request):
    require_expert(request.auth)
    rows = services.assignment_programs_for_expert(request.auth)
    return services.ok({"list": [item for item in rows if item["scoreStatus"] in {"DRAFT", "SUBMITTED"}]})


@api.get("/admin/dashboard", auth=auth)
def dashboard(request):
    require_admin(request.auth)
    return services.ok(services.dashboard_data())


@api.get("/admin/scores", auth=auth)
def admin_scores(request, expertId: int = None, programId: int = None, status: str = None, page: int = 1, pageSize: int = 20):
    require_admin(request.auth)
    return services.ok(
        services.list_score_details(
            expert_id=expertId,
            program_id=programId,
            status=status,
            page=page,
            page_size=pageSize,
        )
    )


@api.get("/admin/exemptions", auth=auth)
def admin_exemptions(request):
    require_admin(request.auth)
    return services.ok(services.list_exemptions())


@api.post("/admin/exemptions", auth=auth)
def update_exemptions(request, payload: ExemptionUpdateIn):
    require_admin(request.auth)
    return services.ok(services.update_program_status(payload.programId, payload.status, request.auth))


def _settings_get(request):
    require_admin(request.auth)
    return services.ok(services.settings_dict())


def _settings_patch(request, payload):
    require_admin(request.auth)
    return services.ok(services.update_settings(payload, request.auth))


@api.get("/settings/scoring", auth=auth)
def scoring_settings(request):
    return _settings_get(request)


@api.get("/admin/settings", auth=auth)
def admin_settings(request):
    return _settings_get(request)


@api.patch("/settings/scoring", auth=auth)
def patch_scoring_settings(request, payload: ScoringSettingIn):
    return _settings_patch(request, payload)


@api.patch("/admin/settings", auth=auth)
def patch_admin_settings(request, payload: ScoringSettingIn):
    return _settings_patch(request, payload)


def _export_response(request, export_type):
    require_admin(request.auth)
    export_file = exports.build_export(export_type, request.GET)
    response = HttpResponse(
        export_file.content,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    encoded_filename = quote(export_file.filename)
    response["Content-Disposition"] = f'attachment; filename="export.xlsx"; filename*=UTF-8\'\'{encoded_filename}'
    return response


@api.get("/exports/{export_type}", auth=auth)
def export_file(request, export_type: str):
    return _export_response(request, export_type)


@api.get("/admin/exports/{export_type}", auth=auth)
def admin_export_file(request, export_type: str):
    return _export_response(request, export_type)
