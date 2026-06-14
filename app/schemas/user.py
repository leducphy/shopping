from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class UserRole(StrEnum):
    USER = "USER"
    ADMIN = "ADMIN"
    SELLER = "SELLER"


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    if "@" not in email:
        raise ValueError("Invalid email address")

    local, _, domain = email.partition("@")
    if not local or not domain or "." not in domain:
        raise ValueError("Invalid email address")

    return email


class AuthCredentials(BaseModel):
    email: str
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return normalize_email(value)


class UserPublic(BaseModel):
    user_id: str
    email: str
    role: UserRole
    created_at: str
    updated_at: str


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserPublic
