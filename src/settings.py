from pathlib import Path

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings read from the environment and an optional .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    aws_profile: str | None = None
    aws_region: str = Field(
        default="us-west-2",
        validation_alias=AliasChoices("AWS_DEFAULT_REGION", "AWS_REGION"),
    )
    bedrock_text_model_id: str = "us.anthropic.claude-sonnet-4-6"
    bedrock_image_model_id: str = "stability.stable-image-ultra-v1:1"
    image_output_dir: Path = Path("output")

    @field_validator("aws_profile", mode="before")
    @classmethod
    def empty_profile_uses_default_credentials(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value
