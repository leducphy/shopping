from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.user import AuthCredentials, AuthTokenResponse, UserPublic
from app.services.auth_dependencies import get_current_user
from app.services.user_service import (
    UserAlreadyExistsError,
    create_access_token,
    create_user,
    get_user_by_email,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def to_public_user(user: dict) -> UserPublic:
    return UserPublic(
        user_id=user["user_id"],
        email=user["email"],
        role=user["role"],
        created_at=user["created_at"],
        updated_at=user["updated_at"],
    )


def build_auth_response(user: dict) -> AuthTokenResponse:
    token, expires_in = create_access_token(
        user_id=user["user_id"],
        email=user["email"],
    )
    return AuthTokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=to_public_user(user),
    )


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(credentials: AuthCredentials) -> AuthTokenResponse:
    try:
        user = create_user(
            email=credentials.email,
            password_hash=hash_password(credentials.password),
        )
    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already exists",
        ) from exc

    return build_auth_response(user)


@router.post("/login", response_model=AuthTokenResponse)
def login(credentials: AuthCredentials) -> AuthTokenResponse:
    user = get_user_by_email(credentials.email)
    if user is None or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return build_auth_response(user)


@router.get("/me", response_model=UserPublic)
def me(current_user: Annotated[dict, Depends(get_current_user)]) -> UserPublic:
    return to_public_user(current_user)
