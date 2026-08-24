import re
from pathlib import Path

import click
from botocore.exceptions import ClientError

from src.ai.bedrock_client import BedrockClient
from src.commands.common import bedrock_exception, resolve_settings
from src.project.scanner import ProjectScanner
from src.ui.terminal import console, show_optimized_prompt, show_project_snapshot


@click.command(name="project-to-image")
@click.argument(
    "project_path",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path("."),
    required=False,
)
@click.option("--profile", help="Optional AWS_PROFILE override.")
@click.option(
    "--region",
    help="Optional AWS_DEFAULT_REGION/AWS_REGION override (default: us-west-2).",
)
@click.option("--text-model", help="Bedrock model used to describe the project.")
@click.option("--image-model", help="Bedrock model used for image generation.")
@click.option("--focus", help="Story or aspect of the project to emphasize.")
@click.option(
    "--aspect-ratio",
    type=click.Choice(["1:1", "16:9", "4:3", "3:2", "21:9", "9:16", "3:4", "2:3"]),
    default="16:9",
    show_default=True,
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["jpeg", "png"]),
    default="png",
    show_default=True,
)
@click.option("--output", type=click.Path(path_type=Path), help="Output image path.")
@click.option("--yes", is_flag=True, help="Generate without asking for confirmation.")
@click.option("--dry-run", is_flag=True, help="Show the project prompt without generating an image.")
def project_to_image_command(
    project_path: Path,
    profile: str | None,
    region: str | None,
    text_model: str | None,
    image_model: str | None,
    focus: str | None,
    aspect_ratio: str,
    output_format: str,
    output: Path | None,
    yes: bool,
    dry_run: bool,
) -> None:
    """Turn a local software project into a technical hero image."""
    try:
        snapshot = ProjectScanner().scan(project_path)
    except ValueError as error:
        raise click.ClickException(str(error)) from error

    show_project_snapshot(snapshot)
    settings = resolve_settings(
        profile=profile,
        region=region,
        text_model=text_model,
        image_model=image_model,
    )
    client = BedrockClient(settings)

    try:
        with console.status("[cyan]Turning the project into visual direction...[/cyan]"):
            optimized = client.project_to_prompt(snapshot, focus, aspect_ratio)
    except (ClientError, ValueError) as error:
        raise bedrock_exception(error) from error
    show_optimized_prompt(optimized)

    if dry_run:
        console.print("[green]✓[/green] Dry run complete; the image model was not called.")
        return
    if not yes and not click.confirm("Generate this image?", default=True):
        console.print("[yellow]Cancelled.[/yellow]")
        return

    project_slug = re.sub(r"[^a-z0-9]+", "-", snapshot.name.lower()).strip("-") or "project"
    output_path = output or settings.image_output_dir / f"{project_slug}-project.{output_format}"
    try:
        with console.status("[cyan]Generating the image with Bedrock...[/cyan]"):
            generated = client.generate_image(
                prompt=optimized.prompt,
                negative_prompt=optimized.negative_prompt,
                output_path=output_path,
                aspect_ratio=aspect_ratio,
                output_format=output_format,
            )
    except (ClientError, ValueError) as error:
        raise bedrock_exception(error) from error
    console.print(f"[green]✓[/green] Imagen generada: [cyan]{generated}[/cyan]")
