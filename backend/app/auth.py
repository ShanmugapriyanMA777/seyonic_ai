"""Authentication, bcrypt password hashing, JWT issuance, and RBAC dependencies."""

from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user: User) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": user.id,
        "username": user.username,
        "role": user.role,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    if not credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    user = db.query(User).filter(User.id == payload.get("sub"), User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authenticated user not found.")
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required for this action.",
        )
    payload = decode_access_token(credentials.credentials)
    user = db.query(User).filter(User.id == payload.get("sub"), User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account inactive or missing.")
    return user


def require_reviewer(user: User = Depends(get_current_user)) -> User:
    if user.role != "reviewer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Reviewer role required for approval decisions. Current role: '{user.role}'.",
        )
    return user


def seed_default_users(db: Session) -> None:
    """Seed local demo RBAC users deterministically if missing."""
    defaults = [
        {
            "id": "USR-REVIEWER-01",
            "username": "reviewer",
            "email": "reviewer@seyonic.local",
            "full_name": "Elena Vance (Principal SRE Reviewer)",
            "role": "reviewer",
            "password": "ReviewerPass!2026",
        },
        {
            "id": "USR-ANALYST-01",
            "username": "analyst",
            "email": "analyst@seyonic.local",
            "full_name": "Marcus Chen (Incident Analyst)",
            "role": "analyst",
            "password": "AnalystPass!2026",
        },
        {
            "id": "USR-VIEWER-01",
            "username": "viewer",
            "email": "viewer@seyonic.local",
            "full_name": "Priya Nair (Read-Only Observer)",
            "role": "viewer",
            "password": "ViewerPass!2026",
        },
    ]
    created_any = False
    for spec in defaults:
        existing = db.query(User).filter(User.username == spec["username"]).first()
        if not existing:
            db.add(
                User(
                    id=spec["id"],
                    username=spec["username"],
                    email=spec["email"],
                    full_name=spec["full_name"],
                    role=spec["role"],
                    password_hash=hash_password(spec["password"]),
                    is_active=True,
                )
            )
            created_any = True
    if created_any:
        db.commit()
