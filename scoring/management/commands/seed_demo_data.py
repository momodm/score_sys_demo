from decimal import Decimal

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.utils import timezone

from scoring import services
from scoring.models import (
    NoScoreReason,
    ProgramStatus,
    ScoreStatus,
    School,
    ScoringAssignment,
    ScoringConfig,
    ScoringExpert,
    ScoringProgram,
    ScoringScore,
    UserRole,
    UserStatus,
)


class Command(BaseCommand):
    help = "Seed reusable demo data for the local score_sys_demo database."

    def handle(self, *args, **options):
        now = timezone.now()

        schools = {}
        for code, name, province in [
            ("SC001", "四川音乐学院", "四川"),
            ("SC002", "成都大学", "四川"),
            ("SC003", "西南民族大学", "四川"),
            ("SC004", "四川师范大学", "四川"),
        ]:
            school, _ = School.objects.update_or_create(
                school_name=name,
                defaults={
                    "school_code": code,
                    "province": province,
                    "address": "四川省成都市",
                    "updated_at": now,
                },
            )
            schools[name] = school

        users = {
            "admin": {
                "name": "评分管理员",
                "password": "Admin@123",
                "role": UserRole.ADMIN,
                "school": None,
                "title": "管理员",
            },
            "expert01": {
                "name": "王专家",
                "password": "Expert@123",
                "role": UserRole.EXPERT,
                "school": "四川音乐学院",
                "title": "教授",
            },
            "expert02": {
                "name": "李专家",
                "password": "Expert@123",
                "role": UserRole.EXPERT,
                "school": "西南民族大学",
                "title": "副教授",
            },
            "expert03": {
                "name": "张专家",
                "password": "Expert@123",
                "role": UserRole.EXPERT,
                "school": "成都大学",
                "title": "教授",
            },
        }
        expert_map = {}
        for account, item in users.items():
            expert, _ = ScoringExpert.objects.update_or_create(
                username=account,
                defaults={
                    "name": item["name"],
                    "password_hash": make_password(item["password"]),
                    "role": item["role"],
                    "school_name": item["school"],
                    "title": item["title"],
                    "status": UserStatus.ENABLED,
                    "updated_at": now,
                },
            )
            expert_map[account] = expert

        programs = [
            {
                "code": "SCDYZ26B01XA0001",
                "hard_code": "SCDYZ26B01XA",
                "name": "星河合唱团",
                "major_category": "一、艺术表演类（集体项目）",
                "sub_category": "声乐",
                "detail_category": "合唱",
                "team_type": "集体",
                "group_name": "甲组",
                "school_name": "成都大学",
                "order_no": 1,
                "status": ProgramStatus.NORMAL,
            },
            {
                "code": "SCDYZ26B01XA0002",
                "hard_code": "SCDYZ26B01XA",
                "name": "锦城合唱团",
                "major_category": "一、艺术表演类（集体项目）",
                "sub_category": "声乐",
                "detail_category": "合唱",
                "team_type": "集体",
                "group_name": "甲组",
                "school_name": "四川音乐学院",
                "order_no": 2,
                "status": ProgramStatus.NORMAL,
            },
            {
                "code": "SCDYZ26B03XB0001",
                "hard_code": "SCDYZ26B03XB",
                "name": "蜀韵舞蹈",
                "major_category": "一、艺术表演类（集体项目）",
                "sub_category": "舞蹈",
                "detail_category": "群舞",
                "team_type": "集体",
                "group_name": "乙组",
                "school_name": "四川师范大学",
                "order_no": 3,
                "status": ProgramStatus.NORMAL,
            },
            {
                "code": "SCDYZ26C05XA0001",
                "hard_code": "SCDYZ26C05XA",
                "name": "海报设计《春潮》",
                "major_category": "三、艺术作品类（学生作品）",
                "sub_category": "设计",
                "detail_category": "视觉传达设计",
                "team_type": "个人",
                "group_name": "甲组",
                "school_name": "西南民族大学",
                "order_no": 4,
                "status": ProgramStatus.NORMAL,
            },
            {
                "code": "SCDYZ26B02XA0001",
                "hard_code": "SCDYZ26B02XA",
                "name": "器乐合奏《山河》",
                "major_category": "一、艺术表演类（集体项目）",
                "sub_category": "器乐",
                "detail_category": "合奏",
                "team_type": "集体",
                "group_name": "甲组",
                "school_name": "四川音乐学院",
                "order_no": 5,
                "status": ProgramStatus.ABANDONED,
            },
        ]
        program_map = {}
        for item in programs:
            program, _ = ScoringProgram.objects.update_or_create(
                code=item["code"],
                defaults={**item, "updated_at": now},
            )
            program_map[item["code"]] = program

        assignments = [
            ("expert01", "SCDYZ26B01XA0001", "manual", "演示手动分配"),
            ("expert01", "SCDYZ26B01XA0002", "manual", "演示同校回避"),
            ("expert01", "SCDYZ26B02XA0001", "manual", "演示弃赛"),
            ("expert02", "SCDYZ26B01XA0001", "majorCategory", "一、艺术表演类（集体项目）"),
            ("expert02", "SCDYZ26B03XB0001", "majorCategory", "一、艺术表演类（集体项目）"),
            ("expert02", "SCDYZ26C05XA0001", "manual", "演示作品评分"),
            ("expert03", "SCDYZ26B01XA0002", "manual", "演示第二专家"),
        ]
        for account, code, mode, value in assignments:
            ScoringAssignment.objects.update_or_create(
                expert=expert_map[account],
                program=program_map[code],
                defaults={"assign_mode": mode, "assign_value": value, "created_at": now},
            )

        ScoringScore.objects.update_or_create(
            expert=expert_map["expert02"],
            program=program_map["SCDYZ26B01XA0001"],
            defaults={
                "score": Decimal("88.50"),
                "comment": "演示已提交分数",
                "status": ScoreStatus.SUBMITTED,
                "submitted_at": now,
                "updated_at": now,
            },
        )
        ScoringScore.objects.update_or_create(
            expert=expert_map["expert02"],
            program=program_map["SCDYZ26C05XA0001"],
            defaults={
                "score": Decimal("91.00"),
                "comment": "演示草稿分数",
                "status": ScoreStatus.DRAFT,
                "submitted_at": None,
                "updated_at": now,
            },
        )
        services.mark_no_score(
            expert_map["expert01"],
            program_map["SCDYZ26B01XA0002"],
            NoScoreReason.SAME_SCHOOL_CONFLICT,
        )
        services.mark_no_score(
            expert_map["expert01"],
            program_map["SCDYZ26B02XA0001"],
            NoScoreReason.ABANDONED,
        )

        config = ScoringConfig.objects.order_by("id").first()
        if config:
            config.min_score = Decimal("0.00")
            config.max_score = Decimal("100.00")
            config.score_precision = 2
            config.allow_edit_after_submit = False
            config.updated_by = expert_map["admin"]
            config.updated_at = now
            config.save()
        else:
            ScoringConfig.objects.create(
                min_score=Decimal("0.00"),
                max_score=Decimal("100.00"),
                score_precision=2,
                allow_edit_after_submit=False,
                updated_by=expert_map["admin"],
                created_at=now,
                updated_at=now,
            )

        self.stdout.write(self.style.SUCCESS("Demo data seeded."))
        self.stdout.write("Admin: admin / Admin@123")
        self.stdout.write("Expert: expert01 / Expert@123")
        self.stdout.write("Expert: expert02 / Expert@123")
