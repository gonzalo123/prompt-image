from importlib.metadata import PackageNotFoundError, version

import click

from src.commands.generate import generate_command

try:
    _VERSION = version("prompt-image")
except PackageNotFoundError:
    _VERSION = "0.1.0"


@click.group()
@click.version_option(version=_VERSION, prog_name="prompt-image")
def cli() -> None:
    """Create AI images from rough ideas with AWS Bedrock."""


cli.add_command(generate_command)


if __name__ == "__main__":
    cli()
