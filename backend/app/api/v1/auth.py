"""Authentication endpoints for Seyonic AI."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.auth import create_access_token, get_current_user, verify_password
from app.database import get_db
from app.models import User
from app.schemas import LoginRequest, TokenResponse, UserOut
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username, User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        record_audit_event(
            db,
            actor=payload.username,
            actor_role="anonymous",
            action="AUTH_LOGIN_FAILED",
            resource_type="user",
            resource_id=payload.username,
            status="DENIED",
            details={"reason": "invalid_credentials"},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    token = create_access_token(user)
    record_audit_event(
        db,
        actor=user.username,
        actor_role=user.role,
        action="AUTH_LOGIN_SUCCESS",
        resource_type="user",
        resource_id=user.id,
        status="OK",
        details={"role": user.role},
    )
    db.commit()
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)):
    return UserOut.model_validate(user)
