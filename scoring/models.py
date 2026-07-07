from django.db import models


class ProgramStatus:
    NORMAL = "normal"
    ABANDONED = "abandoned"


class UserRole:
    ADMIN = "admin"
    EXPERT = "expert"


class UserStatus:
    ENABLED = "enabled"
    DISABLED = "disabled"


class ScoreStatus:
    UNSCORED = "unscored"
    DRAFT = "draft"
    SUBMITTED = "submitted"
    NO_SCORE = "no_score"


class NoScoreReason:
    ABANDONED = "abandoned"
    SAME_SCHOOL_CONFLICT = "same_school_conflict"


class School(models.Model):
    id = models.BigAutoField(primary_key=True)
    user_id = models.IntegerField(null=True, blank=True)
    school_code = models.CharField(max_length=100, null=True, blank=True)
    school_name = models.CharField(max_length=200)
    school_profile = models.TextField(null=True, blank=True)
    province = models.CharField(max_length=100, null=True, blank=True)
    address = models.CharField(max_length=300, null=True, blank=True)
    remark = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "school"

    def __str__(self):
        return self.school_name


class Person(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100)
    user_id = models.IntegerField(null=True, blank=True)
    number = models.CharField(max_length=100, null=True, blank=True)
    card = models.CharField(max_length=20, null=True, blank=True)
    age = models.IntegerField(null=True, blank=True)
    nation = models.CharField(max_length=50, null=True, blank=True)
    gender = models.CharField(max_length=10, null=True, blank=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    job = models.CharField(max_length=100, null=True, blank=True)
    region = models.CharField(max_length=100, null=True, blank=True)
    school = models.ForeignKey(
        School,
        db_column="school",
        null=True,
        blank=True,
        on_delete=models.DO_NOTHING,
    )
    grade = models.CharField(max_length=50, null=True, blank=True)
    department = models.CharField(max_length=100, null=True, blank=True)
    category = models.CharField(max_length=100, null=True, blank=True)
    major = models.CharField(max_length=100, null=True, blank=True)
    group = models.CharField(db_column="group", max_length=100, null=True, blank=True)
    remark = models.TextField(null=True, blank=True)
    job_title = models.CharField(max_length=100, null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "person"

    def __str__(self):
        return self.name


class ScoringProgram(models.Model):
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(max_length=64, unique=True)
    hard_code = models.CharField(max_length=64)
    name = models.CharField(max_length=200)
    major_category = models.CharField(max_length=100)
    sub_category = models.CharField(max_length=100, null=True, blank=True)
    detail_category = models.CharField(max_length=200, null=True, blank=True)
    team_type = models.CharField(max_length=20, null=True, blank=True)
    group_name = models.CharField(max_length=20, null=True, blank=True)
    school_name = models.CharField(max_length=200, null=True, blank=True)
    order_no = models.IntegerField(default=0)
    status = models.CharField(max_length=20, default=ProgramStatus.NORMAL)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "scoring_programs"
        ordering = ["order_no", "id"]

    def __str__(self):
        return f"{self.code} {self.name}"


class ScoringExpert(models.Model):
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100)
    username = models.CharField(max_length=100, unique=True)
    password_hash = models.CharField(max_length=255)
    role = models.CharField(max_length=20, default=UserRole.EXPERT)
    school_name = models.CharField(max_length=200, null=True, blank=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    email = models.CharField(max_length=100, null=True, blank=True)
    title = models.CharField(max_length=100, null=True, blank=True)
    status = models.CharField(max_length=20, default=UserStatus.ENABLED)
    last_login_at = models.DateTimeField(null=True, blank=True)
    login_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "scoring_experts"
        ordering = ["id"]

    @property
    def api_role(self):
        return "ADMIN" if self.role == UserRole.ADMIN else "EXPERT"

    def __str__(self):
        return self.name


class ScoringAssignment(models.Model):
    id = models.BigAutoField(primary_key=True)
    expert = models.ForeignKey(ScoringExpert, on_delete=models.DO_NOTHING)
    program = models.ForeignKey(ScoringProgram, on_delete=models.DO_NOTHING)
    assign_mode = models.CharField(max_length=30)
    assign_value = models.CharField(max_length=200, null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "scoring_assignments"
        unique_together = (("expert", "program"),)
        ordering = ["id"]


class ScoringScore(models.Model):
    id = models.BigAutoField(primary_key=True)
    expert = models.ForeignKey(ScoringExpert, on_delete=models.DO_NOTHING)
    program = models.ForeignKey(ScoringProgram, on_delete=models.DO_NOTHING)
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    comment = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, default=ScoreStatus.UNSCORED)
    no_score_reason = models.CharField(max_length=30, null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "scoring_scores"
        unique_together = (("expert", "program"),)
        ordering = ["id"]


class ScoringConfig(models.Model):
    id = models.BigAutoField(primary_key=True)
    min_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=100)
    score_precision = models.SmallIntegerField(default=2)
    allow_edit_after_submit = models.BooleanField(default=False)
    updated_by = models.ForeignKey(
        ScoringExpert,
        db_column="updated_by",
        null=True,
        blank=True,
        on_delete=models.DO_NOTHING,
        related_name="+",
    )
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "scoring_config"


class ScoringOperationLog(models.Model):
    id = models.BigAutoField(primary_key=True)
    operator_type = models.CharField(max_length=20)
    operator_id = models.BigIntegerField(null=True, blank=True)
    action = models.CharField(max_length=50)
    target_type = models.CharField(max_length=30)
    target_id = models.BigIntegerField(null=True, blank=True)
    detail = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "scoring_operation_logs"
        ordering = ["-created_at", "-id"]
