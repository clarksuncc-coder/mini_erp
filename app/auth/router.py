from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.security import create_access_token, verify_password
from app.database import get_db
from app.deps import get_current_user
from app.errors import unauthorized
from app.models import User
from app.schemas import LoginRequest, LoginResponse, MeResponse, UserBrief

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    user = db.query(User).filter(User.username == body.username).first()
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise unauthorized("Invalid username or password")

    token = create_access_token(
        subject=str(user.id),
        extra={"role": user.role, "username": user.username},
    )
    return LoginResponse(
        access_token=token,
        user=UserBrief.model_validate(user),
    )


@router.get("/me", response_model=MeResponse)
def me(user: User = Depends(get_current_user)) -> MeResponse:
    return MeResponse(
        id=user.id,
        username=user.username,
        name=user.display_name,
        role=user.role,  # type: ignore[arg-type]
        scope_type=user.scope_type,  # type: ignore[arg-type]
        org_id=user.org_id,
    )
