import hashlib
from datetime import datetime, timedelta
from typing import Optional, Tuple

import bcrypt
import jwt

from app.core.config import settings


def hash_password(password: str) -> str:
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def is_bcrypt_hash(password_hash: str) -> bool:
    return (
        password_hash.startswith("$2a$")
        or password_hash.startswith("$2b$")
        or password_hash.startswith("$2y$")
    )


def verify_password(password: str, password_hash: str) -> bool:
    if not is_bcrypt_hash(password_hash):
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


COOKIE_VERSION = 2


def password_stamp(password_hash: str) -> str:
    return hashlib.sha256(password_hash.encode("utf-8")).hexdigest()


def create_access_token(account: str, password_hash: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": account,
        "ph": password_stamp(password_hash),
        "cv": COOKIE_VERSION,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def read_token(token: str) -> Optional[Tuple[str, str]]:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    account = payload.get("sub")
    stamp = payload.get("ph")
    if not isinstance(account, str) or not account:
        return None
    if not isinstance(stamp, str) or not stamp:
        return None
    if payload.get("cv") != COOKIE_VERSION:
        return None
    return account, stamp
