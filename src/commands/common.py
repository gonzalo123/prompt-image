import click
from botocore.exceptions import ClientError

from src.settings import Settings


def resolve_settings(
    *,
    profile: str | None,
    region: str | None,
    text_model: str | None,
    image_model: str | None,
) -> Settings:
    """Resolve CLI overrides on top of environment-backed settings."""

    settings = Settings()
    updates = {
        key: value
        for key, value in {
            "aws_profile": profile,
            "aws_region": region,
            "bedrock_text_model_id": text_model,
            "bedrock_image_model_id": image_model,
        }.items()
        if value is not None
    }
    return settings.model_copy(update=updates)


def bedrock_exception(error: ClientError | ValueError) -> click.ClickException:
    """Turn provider errors into a short, actionable CLI message."""

    if isinstance(error, ValueError):
        return click.ClickException(str(error))

    details = error.response.get("Error", {})
    code = details.get("Code", "ClientError")
    message = details.get("Message", str(error))
    if code == "ResourceNotFoundException" and "end of its life" in message.lower():
        message += " Update BEDROCK_TEXT_MODEL_ID or pass --text-model us.anthropic.claude-sonnet-4-6."
    return click.ClickException(f"Bedrock {code}: {message}")
