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
    account: Optional[str] = None
    username: Optional[str] = None
    password: str


class UserOut(Schema):
    id: int
    name: str
    account: str
    username: Optional[str] = None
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
    status: Optional[Any] = None
    schoolName: Optional[str] = None
    school: Optional[str] = None


class ScoringSettingIn(Schema):
    minScore: Optional[Decimal] = None
    maxScore: Optional[Decimal] = None
    allowEditAfterSubmit: Optional[bool] = None


class ExemptionUpdateIn(Schema):
    programId: int
    status: Any


class ExpertPatchIn(Schema):
    name: Optional[str] = None
    schoolName: Optional[str] = None
    school: Optional[str] = None
    status: Optional[Any] = None
    title: Optional[str] = None


class ExpertCreateIn(Schema):
    name: str
    account: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    schoolName: Optional[str] = None
    school: Optional[str] = None
    title: Optional[str] = None
    status: Any = "ENABLED"
