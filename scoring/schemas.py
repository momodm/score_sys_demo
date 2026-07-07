from decimal import Decimal
from typing import Any, List, Optional

from ninja import Schema


class ApiEnvelope(Schema):
    code: Any = 0
    message: str = "success"
    data: Any = None


class ErrorEnvelope(Schema):
    code: str
    message: str
    errors: Optional[Any] = None


class LoginIn(Schema):
    account: str
    password: str


class UserOut(Schema):
    id: int
    name: str
    account: str
    role: str


class LoginOut(Schema):
    accessToken: str
    refreshToken: str
    tokenType: str = "Bearer"
    expiresIn: int
    user: UserOut


class ProgramOut(Schema):
    id: int
    code: str
    hardCode: str
    name: str
    majorCategory: str
    subCategory: Optional[str] = None
    detailCategory: Optional[str] = None
    teamType: Optional[str] = None
    group: Optional[str] = None
    schoolName: Optional[str] = None
    orderNo: int
    status: str
    averageScore: Optional[Decimal] = None
    rank: Optional[int] = None


class ExpertProgramOut(ProgramOut):
    assignmentId: int
    score: Optional[Decimal] = None
    scoreStatus: str
    noScoreReason: Optional[str] = None
    comment: Optional[str] = None
    submittedAt: Optional[str] = None


class ScoreItemIn(Schema):
    programId: int
    score: Optional[Decimal] = None
    comment: Optional[str] = None


class ScoreSaveIn(Schema):
    items: List[ScoreItemIn]


class ScoreSubmitIn(Schema):
    items: Optional[List[ScoreItemIn]] = None


class ProgramPatchIn(Schema):
    status: Optional[str] = None
    schoolName: Optional[str] = None


class ScoringSettingIn(Schema):
    minScore: Optional[Decimal] = None
    maxScore: Optional[Decimal] = None
    allowEditAfterSubmit: Optional[bool] = None


class ExemptionUpdateIn(Schema):
    programId: int
    status: str


class ExpertPatchIn(Schema):
    name: Optional[str] = None
    schoolName: Optional[str] = None
    status: Optional[str] = None
    title: Optional[str] = None


class ExpertCreateIn(Schema):
    name: str
    account: str
    password: Optional[str] = None
    schoolName: Optional[str] = None
    title: Optional[str] = None
    status: str = "ENABLED"
