import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from scoring.models import Person, School


SENSITIVE_FIELDS = ("card", "phone")


def clean_text(value):
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def clean_int(value):
    value = clean_text(value)
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def clean_datetime(value):
    value = clean_text(value)
    if value is None:
        return None
    parsed = parse_datetime(value)
    if parsed is None:
        return None
    if timezone.is_naive(parsed):
        return timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def normalize_school_name(value):
    value = clean_text(value)
    if value is None:
        return ""
    return "".join(value.split())


class Command(BaseCommand):
    help = "Import sanitized person CSV data into the local demo database."

    def add_arguments(self, parser):
        parser.add_argument("csv_path", help="Path to the source person CSV file.")
        parser.add_argument(
            "--encoding",
            default="gb18030",
            help="CSV encoding. Default: gb18030.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Read and validate the CSV without writing to the database.",
        )

    def handle(self, *args, **options):
        csv_path = Path(options["csv_path"])
        encoding = options["encoding"]
        dry_run = options["dry_run"]

        if not csv_path.exists():
            raise CommandError(f"CSV file not found: {csv_path}")

        rows = self.read_rows(csv_path, encoding)
        importable_rows, skipped_rows = self.prepare_rows(rows)

        existing_school_map = {
            normalize_school_name(school.school_name): school
            for school in School.objects.all()
            if normalize_school_name(school.school_name)
        }
        required_school_names = {
            normalize_school_name(row["school"]): clean_text(row["school"])
            for row in importable_rows
        }
        new_school_count = sum(1 for key in required_school_names if key not in existing_school_map)

        existing_person_ids = set(
            Person.objects.filter(id__in=[row["id"] for row in importable_rows]).values_list(
                "id", flat=True
            )
        )
        update_count = sum(1 for row in importable_rows if row["id"] in existing_person_ids)
        create_count = len(importable_rows) - update_count

        self.stdout.write(f"CSV rows: {len(rows)}")
        self.stdout.write(f"Importable persons: {len(importable_rows)}")
        self.stdout.write(f"Skipped rows: {len(skipped_rows)}")
        self.stdout.write(f"Schools to create: {new_school_count}")
        self.stdout.write(f"Persons to create: {create_count}")
        self.stdout.write(f"Persons to update: {update_count}")
        self.stdout.write("Sensitive fields card/phone will be imported as NULL.")

        for skipped in skipped_rows[:10]:
            self.stdout.write(
                f"Skipped row id={skipped.get('id') or ''}: missing required name or school."
            )
        if len(skipped_rows) > 10:
            self.stdout.write(f"Skipped rows truncated: {len(skipped_rows) - 10} more.")

        if dry_run:
            self.stdout.write(self.style.WARNING("Dry run only; database was not modified."))
            return

        with transaction.atomic():
            school_map = self.upsert_schools(importable_rows, existing_school_map)
            for row in importable_rows:
                school = school_map[normalize_school_name(row["school"])]
                Person.objects.update_or_create(
                    id=row["id"],
                    defaults={
                        "name": clean_text(row["name"]),
                        "user_id": clean_int(row.get("user_id")),
                        "number": clean_text(row.get("number")),
                        "card": None,
                        "age": clean_int(row.get("age")),
                        "nation": clean_text(row.get("nation")),
                        "gender": clean_text(row.get("gender")),
                        "phone": None,
                        "job": clean_text(row.get("job")),
                        "job_title": clean_text(row.get("job_title")),
                        "region": clean_text(row.get("region")),
                        "school": school,
                        "grade": clean_text(row.get("grade")),
                        "department": clean_text(row.get("department")),
                        "category": clean_text(row.get("category")),
                        "major": clean_text(row.get("major")),
                        "group": clean_text(row.get("group")),
                        "remark": clean_text(row.get("remark")),
                        "created_at": clean_datetime(row.get("created_at")) or timezone.now(),
                        "updated_at": clean_datetime(row.get("updated_at")) or timezone.now(),
                    },
                )

            self.reset_person_sequence()

        self.stdout.write(self.style.SUCCESS("Person CSV imported into score_sys_demo."))

    def read_rows(self, csv_path, encoding):
        try:
            with csv_path.open("r", encoding=encoding, newline="") as handle:
                return list(csv.DictReader(handle))
        except UnicodeDecodeError as exc:
            raise CommandError(f"Failed to decode CSV with encoding {encoding}: {exc}") from exc

    def prepare_rows(self, rows):
        importable_rows = []
        skipped_rows = []
        seen_ids = set()
        for row in rows:
            row_id = clean_int(row.get("id"))
            name = clean_text(row.get("name"))
            school = clean_text(row.get("school"))
            if row_id is None or row_id in seen_ids or not name or not school:
                skipped_rows.append(row)
                continue
            row["id"] = row_id
            row["name"] = name
            row["school"] = school
            seen_ids.add(row_id)
            importable_rows.append(row)
        return importable_rows, skipped_rows

    def upsert_schools(self, rows, existing_school_map):
        now = timezone.now()
        school_map = dict(existing_school_map)
        for row in rows:
            key = normalize_school_name(row["school"])
            if key in school_map:
                continue
            school, _ = School.objects.update_or_create(
                school_name=clean_text(row["school"]),
                defaults={
                    "address": clean_text(row.get("region")),
                    "updated_at": now,
                },
            )
            school_map[key] = school
        return school_map

    def reset_person_sequence(self):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT setval(
                    pg_get_serial_sequence('person', 'id'),
                    COALESCE((SELECT MAX(id) FROM person), 1),
                    true
                )
                """
            )
