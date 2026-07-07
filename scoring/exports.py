from io import BytesIO

from openpyxl import Workbook

from . import services


def _write_sheet(sheet, headers, rows):
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    for column_cells in sheet.columns:
        max_length = max(len(str(cell.value or "")) for cell in column_cells)
        sheet.column_dimensions[column_cells[0].column_letter].width = min(max(max_length + 2, 10), 40)


def _score_to_cell(value):
    return "" if value is None else float(value)


def build_export(export_type):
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
    return output.getvalue()
