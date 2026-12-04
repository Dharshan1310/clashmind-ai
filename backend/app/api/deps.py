from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.exceptions import http_unauthorized
from app.core.security import decode_access_token
from app.db.database import get_db
from app.db.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise http_unauthorized("Invalid or expired authentication token.")
    user = db.query(User).filter(User.username == payload["sub"]).first()
    if not user or not user.is_active:
        raise http_unauthorized("User account not found or inactive.")
    return user


def require_leader_or_coleader(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role not in ("leader", "co-leader"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Leader or Co-Leader role required for this operation.",
        )
    return current_user
