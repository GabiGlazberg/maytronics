"""Application configuration loaded only from the process environment."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Safe defaults for the locally runnable application."""

    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    app_host: str = Field(default="0.0.0.0", validation_alias="APP_HOST")
    app_port: int = Field(default=8000, validation_alias="APP_PORT", ge=1, le=65535)
    aws_region: str = Field(default="eu-north-1", validation_alias="AWS_REGION")
    dynamodb_table_name: str = Field(
        default="funny-jokes", validation_alias="DYNAMODB_TABLE_NAME"
    )
    bedrock_model_id: str = Field(
        default="amazon.nova-lite-v1:0", validation_alias="BEDROCK_MODEL_ID"
    )
    bedrock_scoring_enabled: bool = Field(
        default=True, validation_alias="BEDROCK_SCORING_ENABLED"
    )
    joke_api_url: str = Field(
        default="https://official-joke-api.appspot.com/random_joke",
        validation_alias="JOKE_API_URL",
    )
    joke_request_timeout_seconds: float = Field(
        default=5.0, validation_alias="JOKE_REQUEST_TIMEOUT_SECONDS", gt=0
    )


def get_settings() -> Settings:
    """Build settings on demand so tests and callers can inject alternatives."""

    return Settings()
