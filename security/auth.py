import os
from typing import Optional

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash


SECRET_KEY = os.getenv("AUTH_SECRET_KEY", "codemedic-dev-secret-change-in-prod")
TOKEN_MAX_AGE_SECONDS = int(os.getenv("AUTH_TOKEN_TTL_SECONDS", str(60 * 60 * 24 * 7)))

_serializer = URLSafeTimedSerializer(SECRET_KEY, salt="codemedic-auth-v1")


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return check_password_hash(password_hash, password)


def create_access_token(user_id: int, username: str) -> str:
    return _serializer.dumps({"uid": user_id, "username": username})


def decode_access_token(token: str) -> Optional[dict]:
    if not token:
        return None
    try:
        data = _serializer.loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
        if isinstance(data, dict) and "uid" in data:
            return data
        return None
    except (BadSignature, SignatureExpired):
        return None
