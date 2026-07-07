import datetime

import jwt
from django.conf import settings
from django.utils import timezone
from ninja.security import HttpBearer

from .models import ScoringExpert, UserRole, UserStatus


class AppError(Exception):
    def __init__(self, code, message, status=400, errors=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.errors = errors


class AuthBearer(HttpBearer):
    def authenticate(self, request, token):
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=["HS256"])
            user_id = payload.get("sub")
            user = ScoringExpert.objects.get(id=user_id, status=UserStatus.ENABLED)
        except (jwt.PyJWTError, ScoringExpert.DoesNotExist):
            return None
        return user


auth = AuthBearer()


def user_payload(user):
    return {
        "id": user.id,
        "name": user.name,
        "account": user.username,
        "role": user.api_role,
    }


def issue_token(user):
    now = datetime.datetime.utcnow()
    expires = now + datetime.timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {
        "sub": user.id,
        "role": user.role,
        "iat": now,
        "exp": expires,
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm="HS256")
    return token, settings.JWT_EXPIRE_MINUTES * 60


def require_admin(user):
    if not user or user.role != UserRole.ADMIN:
        raise AppError("FORBIDDEN", "需要管理员权限", status=403)


def require_expert(user):
    if not user or user.role != UserRole.EXPERT:
        raise AppError("FORBIDDEN", "需要专家权限", status=403)


def touch_login(user):
    user.last_login_at = timezone.now()
    user.login_count = (user.login_count or 0) + 1
    user.updated_at = timezone.now()
    user.save(update_fields=["last_login_at", "login_count", "updated_at"])
