from copy import copy
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
from pathlib import Path
import re

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from django.db.models import Q

from . import services
from .models import ProgramStatus, ScoreStatus, ScoringAssignment, ScoringProgram, ScoringScore


ACTIVITY_TITLE = "四川省第十一届大学生 艺术展演活动"
TWO_PLACES = Decimal("0.01")
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates" / "excel"


@dataclass
class ExportFile:
    content: bytes
    filename: str


TEMPLATE_EXPORTS = {
    "scoretable": ("score_table_template.xlsx", "成绩表", "score"),
    "score": ("score_table_template.xlsx", "成绩表", "score"),
    "achievement": ("score_table_template.xlsx", "成绩表", "score"),
    "expertsummary": ("expert_summary_template.xlsx", "专家汇总表", "expert"),
    "expertscores": ("expert_summary_template.xlsx", "专家汇总表", "expert"),
    "publictable": ("public_table_template.xlsx", "公示表", "public"),
    "public": ("public_table_template.xlsx", "公示表", "public"),
    "notice": ("public_table_template.xlsx", "公示表", "public"),
    "formula": ("public_table_template.xlsx", "公示表", "public"),
}


def _write_sheet(sheet, headers, rows):
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    for column_cells in sheet.columns:
        max_length = max(len(str(cell.value or "")) for cell in column_cells)
        sheet.column_dimensions[column_cells[0].column_letter].width = min(max(max_length + 2, 10), 40)


def _score_to_cell(value):
    return "" if value is None else float(value)


def _decimal_score(value):
    if value is None:
        return None
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _safe_filename(value):
    name = re.sub(r'[<>:"/\\|?*]+', "-", str(value or "").strip())
    name = re.sub(r"\s+", " ", name).strip(" .")
    return name or "评分导出"


def _query_value(options, *names):
    if not options:
        return None
    for name in names:
        if hasattr(options, "get"):
            value = options.get(name)
            if value not in (None, ""):
                return value
    return None


def _export_title(options, programs):
    explicit = _query_value(options, "title", "projectName", "name")
    if explicit:
        return explicit
    if programs:
        first = programs[0]
        parts = [first.major_category, first.sub_category, first.detail_category, first.group_name]
        return "-".join(str(part) for part in parts if part)
    return "评分项目"


def _filtered_programs(options):
    queryset = ScoringProgram.objects.all().order_by("order_no", "id")
    major_category = _query_value(options, "majorCategory", "major_category")
    sub_category = _query_value(options, "subCategory", "sub_category")
    detail_category = _query_value(options, "detailCategory", "detail_category")
    group_name = _query_value(options, "group", "groupName", "group_name")
    status = _query_value(options, "status")
    keyword = _query_value(options, "keyword")
    keywords = _query_value(options, "keywords")
    if major_category:
        queryset = queryset.filter(major_category=major_category)
    if sub_category:
        queryset = queryset.filter(sub_category=sub_category)
    if detail_category:
        queryset = queryset.filter(detail_category=detail_category)
    if group_name:
        queryset = queryset.filter(group_name=group_name)
    if status:
        queryset = queryset.filter(status=services.lower_status(status))
    if keyword:
        queryset = queryset.filter(
            Q(code__icontains=keyword)
            | Q(name__icontains=keyword)
            | Q(major_category__icontains=keyword)
            | Q(sub_category__icontains=keyword)
            | Q(detail_category__icontains=keyword)
        )
    if keywords:
        query = Q()
        for item in str(keywords).split(","):
            word = item.strip()
            if not word:
                continue
            query |= (
                Q(code__icontains=word)
                | Q(name__icontains=word)
                | Q(major_category__icontains=word)
                | Q(sub_category__icontains=word)
                | Q(detail_category__icontains=word)
            )
        if query:
            queryset = queryset.filter(query)
    return list(queryset)


def _copy_cell_style(source, target):
    if source.has_style:
        target._style = copy(source._style)
    if source.number_format:
        target.number_format = source.number_format


def _copy_row_style(sheet, source_row, target_row, max_col):
    sheet.row_dimensions[target_row].height = sheet.row_dimensions[source_row].height
    for col in range(1, max_col + 1):
        _copy_cell_style(sheet.cell(source_row, col), sheet.cell(target_row, col))


def _ensure_rows(sheet, start_row, row_count, max_col):
    needed_last_row = start_row + max(row_count, 1) - 1
    if needed_last_row > sheet.max_row:
        template_row = sheet.max_row
        for row in range(sheet.max_row + 1, needed_last_row + 1):
            _copy_row_style(sheet, template_row, row, max_col)


def _clear_data_area(sheet, start_row, max_col):
    for row in range(start_row, sheet.max_row + 1):
        for col in range(1, max_col + 1):
            sheet.cell(row, col).value = None


def _set_titles(sheet, max_col, project_title, table_title, header_row):
    merge_ref = f"A1:{get_column_letter(max_col)}1"
    if merge_ref not in [str(item) for item in sheet.merged_cells.ranges]:
        sheet.merge_cells(merge_ref)
    sheet["A1"] = ACTIVITY_TITLE
    sheet["A2"] = project_title
    if header_row == 4:
        merge_ref = f"A3:{get_column_letter(max_col)}3"
        if merge_ref not in [str(item) for item in sheet.merged_cells.ranges]:
            sheet.merge_cells(merge_ref)
        sheet["A3"] = table_title


def _prepare_expert_summary_template(sheet):
    if sheet.max_row >= 3 and sheet["A3"].value == "序号":
        sheet.insert_rows(3)
        sheet.merge_cells("A3:G3")
        for col in range(1, 8):
            _copy_cell_style(sheet.cell(2, col), sheet.cell(3, col))
        sheet.row_dimensions[3].height = 30
        sheet.row_dimensions[4].height = 25


def _score_display(score):
    value = _decimal_score(score)
    return None if value is None else float(value)


def _score_status_cell(program, score_row, expert):
    score, status, reason, _comment, _submitted_at = services.score_effective_state(expert, program, score_row)
    if program.status == ProgramStatus.ABANDONED or reason == "abandoned":
        return "弃赛"
    if reason == "same_school_conflict":
        return "回避"
    if status != ScoreStatus.SUBMITTED:
        return None
    return _score_display(score)


def _rank_maps(programs):
    averages, ranks = services.score_summary_maps(programs)
    return averages, ranks


def _score_maps(programs):
    assignments = list(
        ScoringAssignment.objects.filter(program_id__in=[program.id for program in programs])
        .select_related("expert", "program")
        .order_by("expert_id", "program__order_no")
    )
    experts = []
    seen_experts = set()
    for assignment in assignments:
        if assignment.expert_id not in seen_experts:
            experts.append(assignment.expert)
            seen_experts.add(assignment.expert_id)
    scores = {
        (item.expert_id, item.program_id): item
        for item in ScoringScore.objects.filter(
            expert_id__in=[expert.id for expert in experts],
            program_id__in=[program.id for program in programs],
        )
    }
    assigned_experts = {program.id: [] for program in programs}
    for assignment in assignments:
        assigned_experts.setdefault(assignment.program_id, []).append(assignment.expert)
    return experts, assigned_experts, scores


def _program_project_name(program):
    return program.detail_category or program.sub_category or program.name


def _fill_score_table(sheet, programs, experts, assigned_experts, scores, averages, ranks):
    max_col = 11
    header_row = 4
    data_start = 5
    _set_titles(sheet, max_col, sheet["A2"].value, "成绩表", header_row)
    for offset in range(5):
        sheet.cell(header_row, 5 + offset).value = f"专家{offset + 1}"
    _ensure_rows(sheet, data_start, len(programs), max_col)
    _clear_data_area(sheet, data_start, max_col)
    for index, program in enumerate(programs, start=1):
        row = data_start + index - 1
        values = [index, program.code, program.school_name, ""]
        row_experts = assigned_experts.get(program.id, [])[:5]
        for expert in row_experts:
            values.append(_score_status_cell(program, scores.get((expert.id, program.id)), expert))
        values.extend([None] * (5 - len(row_experts)))
        values.extend([_score_display(averages.get(program.id)), ranks.get(program.id)])
        for col, value in enumerate(values, start=1):
            sheet.cell(row, col).value = value


def _fill_expert_summary(sheet, programs, experts, assigned_experts, scores):
    _prepare_expert_summary_template(sheet)
    max_col = 7
    header_row = 4
    data_start = 5
    _set_titles(sheet, max_col, sheet["A2"].value, "专家汇总表", header_row)
    for offset in range(5):
        sheet.cell(header_row, 3 + offset).value = f"专家{offset + 1}"
    _ensure_rows(sheet, data_start, len(programs), max_col)
    _clear_data_area(sheet, data_start, max_col)
    for index, program in enumerate(programs, start=1):
        row = data_start + index - 1
        values = [index, program.code]
        row_experts = assigned_experts.get(program.id, [])[:5]
        for expert in row_experts:
            values.append(_score_status_cell(program, scores.get((expert.id, program.id)), expert))
        values.extend([None] * (5 - len(row_experts)))
        for col, value in enumerate(values, start=1):
            sheet.cell(row, col).value = value


def _fill_public_table(sheet, programs, averages, ranks):
    max_col = 7
    header_row = 4
    data_start = 5
    _set_titles(sheet, max_col, sheet["A2"].value, "公示表", header_row)
    _ensure_rows(sheet, data_start, len(programs), max_col)
    _clear_data_area(sheet, data_start, max_col)
    for index, program in enumerate(programs, start=1):
        row = data_start + index - 1
        values = [
            index,
            program.code,
            program.school_name,
            _program_project_name(program),
            "",
            _score_display(averages.get(program.id)),
            ranks.get(program.id),
        ]
        for col, value in enumerate(values, start=1):
            sheet.cell(row, col).value = value


def _template_export(export_type, options):
    template_name, table_title, kind = TEMPLATE_EXPORTS[export_type.lower()]
    programs = _filtered_programs(options)
    title = _export_title(options, programs)
    workbook = load_workbook(TEMPLATE_DIR / template_name)
    sheet = workbook.active
    sheet.title = table_title
    sheet["A2"] = title
    averages, ranks = _rank_maps(programs)
    experts, assigned_experts, scores = _score_maps(programs)
    if kind == "score":
        _fill_score_table(sheet, programs, experts, assigned_experts, scores, averages, ranks)
    elif kind == "expert":
        _fill_expert_summary(sheet, programs, experts, assigned_experts, scores)
    else:
        _fill_public_table(sheet, programs, averages, ranks)
    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return ExportFile(output.getvalue(), f"{_safe_filename(title)}{table_title}.xlsx")


def _simple_export(export_type):
    workbook = Workbook()
    sheet = workbook.active
    export_type = export_type or "scoreDetails"

    if export_type == "programs":
        sheet.title = "节目"
        programs = services.list_programs(page=1, page_size=10000)["list"]
        _write_sheet(
            sheet,
            ["节目ID", "节目编码", "节目名称", "大类", "子类", "细分", "组别", "学校", "状态", "平均分", "排名"],
            [
                [
                    item["id"],
                    item["code"],
                    item["name"],
                    item["majorCategory"],
                    item["subCategory"],
                    item["detailCategory"],
                    item["group"],
                    item["schoolName"],
                    item["status"],
                    _score_to_cell(item["averageScore"]),
                    item["rank"] or "",
                ]
                for item in programs
            ],
        )
    elif export_type == "experts":
        sheet.title = "专家"
        experts = services.list_experts(page=1, page_size=10000)["list"]
        _write_sheet(
            sheet,
            ["专家ID", "姓名", "账号", "学校", "角色", "状态", "应评", "已提交", "未评", "无需评分", "完成率"],
            [
                [
                    item["id"],
                    item["name"],
                    item["account"],
                    item["schoolName"],
                    item["role"],
                    item["status"],
                    item.get("requiredScoreCount", ""),
                    item.get("scoredCount", ""),
                    item.get("unscoredCount", ""),
                    item.get("noScoreCount", ""),
                    _score_to_cell(item.get("completionRate")),
                ]
                for item in experts
            ],
        )
    elif export_type == "assignments":
        sheet.title = "分配"
        rows = services.list_assignments()
        _write_sheet(
            sheet,
            ["分配ID", "专家", "节目编码", "节目名称", "分配方式", "分配值", "分配时间"],
            [
                [
                    item["id"],
                    item["expertName"],
                    item["programCode"],
                    item["programName"],
                    item["assignMode"],
                    item["assignValue"],
                    item["createdAt"],
                ]
                for item in rows
            ],
        )
    elif export_type == "summary":
        sheet.title = "汇总排名"
        programs = services.list_programs(page=1, page_size=10000)["list"]
        _write_sheet(
            sheet,
            ["节目编码", "节目名称", "学校", "大类", "组别", "平均分", "排名"],
            [
                [
                    item["code"],
                    item["name"],
                    item["schoolName"],
                    item["majorCategory"],
                    item["group"],
                    _score_to_cell(item["averageScore"]),
                    item["rank"] or "",
                ]
                for item in programs
            ],
        )
    elif export_type == "unscored":
        sheet.title = "未评分"
        details = services.list_score_details(status="UNSCORED", page=1, page_size=10000)["list"]
        _write_sheet(
            sheet,
            ["专家", "节目编码", "节目名称", "学校", "状态"],
            [
                [item["expertName"], item["programCode"], item["programName"], item["schoolName"], item["scoreStatus"]]
                for item in details
            ],
        )
    elif export_type == "noScore":
        sheet.title = "无需评分"
        details = services.list_score_details(status="NO_SCORE", page=1, page_size=10000)["list"]
        _write_sheet(
            sheet,
            ["专家", "节目编码", "节目名称", "学校", "原因"],
            [
                [item["expertName"], item["programCode"], item["programName"], item["schoolName"], item["noScoreReason"]]
                for item in details
            ],
        )
    elif export_type == "progress":
        sheet.title = "进度"
        dashboard = services.dashboard_data()
        _write_sheet(
            sheet,
            ["指标", "数值"],
            [
                ["节目总数", dashboard["programTotal"]],
                ["专家总数", dashboard["expertTotal"]],
                ["应评分数", dashboard["requiredScoreCount"]],
                ["已提交数", dashboard["scoredCount"]],
                ["未评分数", dashboard["unscoredCount"]],
                ["无需评分数", dashboard["noScoreCount"]],
                ["完成率", float(dashboard["completionRate"])],
            ],
        )
    else:
        sheet.title = "评分明细"
        details = services.list_score_details(page=1, page_size=10000)["list"]
        _write_sheet(
            sheet,
            ["专家", "节目编码", "节目名称", "大类", "组别", "学校", "分数", "状态", "无需评分原因", "提交时间"],
            [
                [
                    item["expertName"],
                    item["programCode"],
                    item["programName"],
                    item["majorCategory"],
                    item["group"],
                    item["schoolName"],
                    _score_to_cell(item["score"]),
                    item["scoreStatus"],
                    item["noScoreReason"],
                    item["submittedAt"],
                ]
                for item in details
            ],
        )

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return ExportFile(output.getvalue(), f"scoring_{export_type}.xlsx")


def build_export(export_type, options=None):
    export_type = export_type or "scoreDetails"
    if export_type.lower() in TEMPLATE_EXPORTS:
        return _template_export(export_type, options)
    return _simple_export(export_type)
