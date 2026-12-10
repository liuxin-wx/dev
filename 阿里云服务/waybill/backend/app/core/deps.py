from typing import Generator, Optional
from urllib.parse import unquote

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import password_stamp, read_token
from app.models.tables import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token = ""
    if credentials is not None and credentials.scheme.lower() == "bearer":
        token = credentials.credentials
    if not token:
        token = unquote(request.cookies.get("waybill_token") or "")
    if not token:
        raise HTTPException(status_code=401, detail="未登录")
    parsed = read_token(token)
    if parsed is None:
        raise HTTPException(status_code=401, detail="未登录")
    account, stamp = parsed
    user = db.query(User).filter(User.account == account).first()
    if user is None or stamp != password_stamp(user.password_hash):
        raise HTTPException(status_code=401, detail="未登录")
    return user
