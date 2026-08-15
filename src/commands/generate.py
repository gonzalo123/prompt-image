from pathlib import Path

import click
from botocore.exceptions import ClientError

from src.ai.bedrock_client import BedrockClient
from src.application.generate_image import ImageGenerationService
from src.commands.common import bedrock_exception, resolve_settings
from src.ui.terminal import (
    collect_answers,
    console,
    show_answers,
    show_optimized_prompt,
    show_welcome,
)


@click.command(name="generate")
@click.argument("rough_prompt", required=False)
@click.option("--profile", help="Optional AWS_PROFILE override.")
@click.option(
    "--region",
    help="Optional AWS_DEFAULT_REGION/AWS_REGION override (default: us-west-2).",
)
@click.option("--text-model", help="Bedrock model used to grill and optimize the prompt.")
@click.option("--image-model", help="Bedrock model used for image generation.")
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
    default="jpeg",
    show_default=True,
)
@click.option("--output", type=click.Path(path_type=Path), help="Output image path.")
@click.option("--skip-grilling", is_flag=True, help="Use the original prompt without questions.")
@click.option("--yes", is_flag=True, help="Generate without asking for confirmation.")
@click.option("--dry-run", is_flag=True, help="Show the optimized prompt without generating an image.")
def generate_command(
    rough_prompt: str | None,
    profile: str | None,
    region: str | None,
    text_model: str | None,
    image_model: str | None,
    aspect_ratio: str,
    output_format: str,
    output: Path | None,
    skip_grilling: bool,
    yes: bool,
    dry_run: bool,
) -> None:
    """Turn ROUGH_PROMPT into an AI-generated image."""
    show_welcome()
    rough_prompt = rough_prompt or click.prompt("Describe la imagen que quieres crear")
    settings = resolve_settings(
        profile=profile,
        region=region,
        text_model=text_model,
        image_model=image_model,
    )
    client = BedrockClient(settings)

    answers: dict[str, str] = {}
    if skip_grilling:
        console.print("[yellow]Grilling omitido.[/yellow]")
    else:
        try:
            with console.status("[cyan]Preparando las preguntas...[/cyan]"):
                questions = client.create_grilling_questions(rough_prompt)
        except (ClientError, ValueError) as error:
            raise bedrock_exception(error) from error
        answers = collect_answers(questions)
        show_answers(answers)

    service = ImageGenerationService(client)
    try:
        with console.status("[cyan]Traduciendo y optimizando el prompt...[/cyan]"):
            optimized = service.optimize(rough_prompt, answers, aspect_ratio, not skip_grilling)
    except (ClientError, ValueError) as error:
        raise bedrock_exception(error) from error
    show_optimized_prompt(optimized)

    if dry_run:
        console.print("[green]✓[/green] Dry run completado; no se ha llamado al modelo de imágenes.")
        return
    if not yes and not click.confirm("¿Generar esta imagen?", default=True):
        console.print("[yellow]Cancelado.[/yellow]")
        return

    output_path = output or settings.image_output_dir / f"image.{output_format}"
    try:
        with console.status("[cyan]Generando imagen con Bedrock...[/cyan]"):
            generated = service.generate(optimized, output_path, aspect_ratio, output_format)
    except (ClientError, ValueError) as error:
        raise bedrock_exception(error) from error
    console.print(f"[green]✓[/green] Imagen generada: [cyan]{generated}[/cyan]")
