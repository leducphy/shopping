from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = Field(default="local", alias="APP_ENV")
    aws_region: str = Field(default="ap-southeast-1", alias="AWS_REGION")
    aws_access_key_id: str = Field(default="local", alias="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: str = Field(default="local", alias="AWS_SECRET_ACCESS_KEY")
    dynamodb_endpoint_url: str | None = Field(
        default=None,
        alias="DYNAMODB_ENDPOINT_URL",
    )
    dynamodb_table_name: str = Field(
        default="shopping-cart",
        alias="DYNAMODB_TABLE_NAME",
    )
    jwt_secret_key: str = Field(
        default="change-me-local-jwt-secret-minimum-32-bytes",
        alias="JWT_SECRET_KEY",
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=30,
        alias="ACCESS_TOKEN_EXPIRE_MINUTES",
    )

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
