from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from scoring.models import ScoringExpert, UserRole, UserStatus


DEMO_ACCOUNTS = [
    {
        "username": "admin",
        "name": "评分管理员",
        "password": "Admin@123",
        "role": UserRole.ADMIN,
        "school_name": None,
        "title": "管理员",
    },
    {
        "username": "expert01",
        "name": "王专家",
        "password": "Expert@123",
        "role": UserRole.EXPERT,
        "school_name": "四川音乐学院",
        "title": "教授",
    },
    {
        "username": "expert02",
        "name": "李专家",
        "password": "Expert@123",
        "role": UserRole.EXPERT,
        "school_name": "西南民族大学",
        "title": "副教授",
    },
]


class Command(BaseCommand):
    help = "Ensure local demo login accounts exist in score_sys_demo."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print planned account changes without writing to the database.",
        )

    def handle(self, *args, **options):
        database_name = connection.settings_dict.get("NAME")
        if database_name != "score_sys_demo":
            raise CommandError(
                f"Safety stop: ensure_demo_accounts may only write score_sys_demo, current database is {database_name!r}."
            )

        dry_run = options["dry_run"]
        existing = {
            account.username: account
            for account in ScoringExpert.objects.filter(
                username__in=[item["username"] for item in DEMO_ACCOUNTS]
            )
        }

        creates = [item for item in DEMO_ACCOUNTS if item["username"] not in existing]
        updates = [item for item in DEMO_ACCOUNTS if item["username"] in existing]

        self.stdout.write(f"Target database: {database_name}")
        self.stdout.write(f"Accounts to create: {len(creates)}")
        self.stdout.write(f"Accounts to update: {len(updates)}")
        for item in creates:
            self.stdout.write(f"CREATE {item['username']} role={item['role']}")
        for item in updates:
            self.stdout.write(f"UPDATE {item['username']} role={item['role']}")

        if dry_run:
            self.stdout.write(self.style.WARNING("Dry run only; database was not modified."))
            return

        now = timezone.now()
        with transaction.atomic():
            for item in DEMO_ACCOUNTS:
                ScoringExpert.objects.update_or_create(
                    username=item["username"],
                    defaults={
                        "name": item["name"],
                        "password_hash": make_password(item["password"]),
                        "role": item["role"],
                        "school_name": item["school_name"],
                        "title": item["title"],
                        "status": UserStatus.ENABLED,
                        "updated_at": now,
                    },
                )

        self.stdout.write(self.style.SUCCESS("Demo accounts ensured."))
